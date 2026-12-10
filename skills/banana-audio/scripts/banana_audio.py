#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Erase one described sound from a recording, by letting an image model edit its spectrogram.

  look   rec.wav [--at 12 | --at 7:8.4]                         draw it: where is the sound, what does it look like?
  erase  rec.wav -o clean.wav --at 7:8.4 --what "how it looks"  erase it

The edited picture only serves as a mask: output = input x gain, never above 1, with the input's own phase. So nothing
is generated, and everything outside the spans you name stays as it was.

Needs ffmpeg, numpy and a Gemini API key in GEMINI_API_KEY. GOOGLE_GEMINI_BASE_URL points it at Vertex AI or at any
gateway that speaks the same API. With --by-hand it needs no key: you edit the pictures yourself.

Exit status: 0 = done, 1 = stopped without a result, 2 = wrong arguments, 3 = there is a result, but the tool's own
check rejects it.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import itertools
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# One picture: 24 kHz sound, 768 frames x 512 frequency bins = 8.2 s x 0-12 kHz, drawn at twice that size (3:2).
RATE, N_FFT, HOP = 24000, 1024, 256
COLS, ROWS = 768, 512
PICTURE_SECONDS = HOP * (COLS - 1) / RATE
OVERLAP = 94  # frames that neighbouring pictures share at least (1 s)
FLOOR = -80.0  # dB below the loudest spot of a picture; anything quieter is black
DEEPEST = -60.0  # dB; how far a spot is turned down where the edited picture is black
ALIKE = 0.8  # two edits of one picture that correlate less than this don't show the same sound
REDRAWN = 0.02  # share of the loud spots that may come back louder
FAINT = -30.0  # dB; an edited picture without any spot above this is all but black
REJECTED = 3  # exit status when the tool's own check rejects the result
MAX_SECONDS = 60.0  # per call, all spans together

MODEL = "gemini-nano-banana-3"
API = "https://generativelanguage.googleapis.com"
EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
RETRY_AFTER = (5, 15, 45, 90)  # s between the attempts when the API is busy
PARALLEL = 4  # pictures sent at the same time


# ---------- sound in and out ----------


def run(cmd, data=None):
    """Run a program, feed it `data` and return its output; stop with its error message if it fails."""
    try:
        done = subprocess.run(cmd, input=data, capture_output=True)
    except FileNotFoundError:
        sys.exit(f"{cmd[0]} not found: install ffmpeg first")
    if done.returncode:
        sys.exit(f"{cmd[0]} failed: {done.stderr.decode(errors='replace').strip()[-600:]}")
    return done.stdout


FFMPEG = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]


def probe(path):
    """Sample rate and number of channels of the first audio stream."""
    out = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels",
            "-of",
            "json",
            str(path),
        ]
    )
    streams = json.loads(out).get("streams")
    if not streams:
        sys.exit(f"{path} has no audio")
    return int(streams[0]["sample_rate"]), int(streams[0]["channels"])


def decode(path, rate, channels, start=None, seconds=None):
    """Samples x channels, as 32-bit floats."""
    window = [] if start is None else ["-ss", f"{start:.6f}", "-t", f"{seconds:.6f}"]
    raw = run(
        FFMPEG + window + ["-i", str(path), "-map", "0:a:0", "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"]
    )
    return np.frombuffer(raw, "<f4").reshape(-1, channels)


def write_wav(path, pieces, rate):
    """Write the pieces one after the other as a 24-bit WAV, without joining them in memory."""
    cmd = FFMPEG + [
        "-f",
        "f32le",
        "-ar",
        str(rate),
        "-ac",
        str(pieces[0].shape[1]),
        "-i",
        "-",
        "-c:a",
        "pcm_s24le",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for piece in pieces:
            process.stdin.write(piece.astype("<f4").tobytes())
    if process.returncode:
        sys.exit(f"could not write {path}")


def stft(x, n, hop, first, count):
    """`count` frames of n samples, centred on first + k * hop. Samples beyond the ends count as silence."""
    begin, need = first - n // 2, (count - 1) * hop + n
    padded = np.zeros(need)
    a, b = max(begin, 0), min(begin + need, len(x))
    if b > a:
        padded[a - begin : b - begin] = x[a:b]
    frames = np.lib.stride_tricks.sliding_window_view(padded, n)[::hop]
    return np.fft.rfft(frames * np.hanning(n + 1)[:-1], axis=1).T


def istft(spectra, n, hop):
    window = np.hanning(n + 1)[:-1]
    out = np.zeros((spectra.shape[1] - 1) * hop + n)
    norm = np.zeros_like(out)
    for k, frame in enumerate(np.fft.irfft(spectra.T, n, axis=1) * window):
        out[k * hop : k * hop + n] += frame
        norm[k * hop : k * hop + n] += window**2
    return out / np.maximum(norm, 1e-8)


# ---------- pictures ----------

WIDTH = 1536  # of the labelled pictures

# A 4 x 5 pixel font, one hex digit per row, so that the labels need no font file.
GLYPHS = dict(
    zip(
        "0123456789.kszABDEFHMORTV",
        (
            "69996 26227 6924f e161e 99f11 f8e1e 68e96 f1244 69696 69711 00002 9aca9 07861e 0f24f "
            "699f9 e9e9e e999e f8e8f f8e88 99f99 9ff99 69996 e9ea9 f4444 99966"
        ).split(),
    )
)


def stamp(image, x, y, text, size=3):
    """Write `text` into the image."""
    for char in text:
        for r, row in enumerate(GLYPHS.get(char, "")):
            for c in range(4):
                if int(row, 16) >> (3 - c) & 1:
                    image[y + r * size : y + (r + 1) * size, x + c * size : x + (c + 1) * size] = 255
        x += 5 * size


def spectrum(x, t0, count, columns=None):
    """Loudness over pitch and time (ROWS x count), from t0 on.

    It adds up the power of all channels: in a mono mix, a stereo sound whose halves are opposite would vanish.
    With `columns`, the frames are pooled to that many and the loudest one wins, or short sounds would get lost.
    """
    out = np.zeros((ROWS, columns or count), np.float32)
    for k in range(0, count, 4096):  # in portions: an hour has 340,000 frames
        n = min(4096, count - k)
        power = 0
        for channel in range(x.shape[1]):
            power = power + np.abs(stft(x[:, channel], N_FFT, HOP, round(t0 * RATE) + k * HOP, n)[:ROWS]) ** 2
        loudness = np.sqrt(power / x.shape[1])
        if columns is None:
            out[:, k : k + n] = loudness
        else:
            at = np.arange(k, k + n) * columns // count
            for column in np.unique(at):
                out[:, column] = np.maximum(out[:, column], loudness[:, at == column].max(1))
    return out


def stretch(x, t0, seconds):
    """The spectrum of any stretch, with no more columns than a labelled picture can show."""
    count = max(int(np.ceil(seconds * RATE / HOP)), 2)
    return spectrum(x, t0, count, WIDTH if count > WIDTH else None)


def to_db(loudness, loudest):
    return np.clip(20 * np.log10(loudness / loudest + 1e-12), FLOOR, 0)


def to_grey(db):
    """Low pitch at the bottom, loudest = white."""
    return np.flipud(np.clip((db - FLOOR) / -FLOOR * 255, 0, 255).round().astype(np.uint8))


def save_png(path, image):
    height, width = image.shape
    run(
        FFMPEG
        + [
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-s",
            f"{width}x{height}",
            "-i",
            "-",
            "-frames:v",
            "1",
            "-pix_fmt",
            "rgb24",
            str(path),
        ],
        image.tobytes(),
    )


def load_edited(path):
    """An edited picture, back in dB on the grid of the one that was sent. Transparent counts as black."""
    data = path.read_bytes()  # piped in, so that a JPEG named .png still reads
    size = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            "-",
        ],
        data,
    )
    size = json.loads(size)["streams"][0]
    if abs(size["width"] / size["height"] / (COLS / ROWS) - 1) > 0.04:
        sys.exit(
            f"{path} is {size['width']}x{size['height']}. It has to keep the 3:2 frame of the picture that was sent; "
            "delete it and edit again."
        )
    grey = run(
        FFMPEG
        + [
            "-i",
            "-",
            "-vf",
            f"format=gbrap,premultiply=inplace=1,scale={COLS}:{ROWS}:flags=area",
            "-frames:v",
            "1",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ],
        data,
    )
    return np.flipud(np.frombuffer(grey, np.uint8).reshape(ROWS, COLS).astype(float)) / 255 * -FLOOR + FLOOR


def labelled(panels, t0, seconds, height, marks=()):
    """Stack (title, dB) panels over one time axis, with a kHz scale on the left and a dashed line at each mark."""
    left, gap = 84, 34
    image = np.zeros((len(panels) * (height + gap) + 30, left + WIDTH), np.uint8)
    step = next(s for s in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800) if seconds / s <= 12 or s == 1800)
    ticks = np.arange(np.ceil(t0 / step) * step, t0 + seconds, step)
    for i, (title, db) in enumerate(panels):
        top = i * (height + gap) + gap
        rows = np.arange(height) * ROWS // height
        panel = to_grey(db)[rows][:, np.arange(WIDTH) * db.shape[1] // WIDTH]
        for khz in range(0, 13, 1 if height > 800 else 2):
            y = int(height * (1 - khz / 12))
            stamp(image, 6, max(min(top + y, top + height - 1) - 8, 0), f"{khz}k")
            if 0 < y < height:
                panel[y, ::8] = np.maximum(panel[y, ::8], 110)
        for tick in ticks:
            x = int((tick - t0) / seconds * WIDTH)
            panel[::8, x] = np.maximum(panel[::8, x], 110)
        for mark in marks:
            x = int((mark - t0) / seconds * WIDTH)
            if 0 < x < WIDTH - 1:
                panel[np.arange(height) % 16 < 8, x] = 255
        image[top : top + height, left:] = panel
        stamp(image, left, top - 24, title)
    for tick in ticks:
        x = left + int((tick - t0) / seconds * WIDTH) + 2
        if x + 15 * len(f"{tick:g}s") < image.shape[1]:
            stamp(image, x, image.shape[0] - 22, f"{tick:g}s")
    return image


# ---------- the image model ----------


def build_prompt(what, keep, hz, share):
    where = ""
    if share:
        where = f" It is only between {100 * share[0]:.0f}% and {100 * share[1]:.0f}% of the image's width."
    if hz:
        low, high = (min(max(h / 12000, 0), 1) * 100 for h in hz)
        where += (
            f" It lies between {hz[0] / 1000:g} and {hz[1] / 1000:g} kHz, that is from {low:.0f}% to {high:.0f}% "
            "of the way up the image."
        )
    return (
        "This grayscale image is the spectrogram of a sound recording. Time runs left to right over "
        f"{PICTURE_SECONDS:.1f} seconds, frequency runs from 0 Hz at the bottom to 12 kHz at the top, and brightness is "
        "loudness. One unwanted sound lies over the "
        f"recording. How the unwanted sound looks: {what.strip().rstrip('.')}.{where} How the wanted sound looks: "
        f"{keep.strip().rstrip('.')}. Erase all of the unwanted sound, and fill what was behind it with what the wanted "
        "sound around it shows, or with pure black where there was silence. Keep everything else exactly where it is, "
        "with the same brightness. "
        "Same framing, no border, no axes, no text, grayscale only."
    )


def endpoint(base, model):
    """`base` is a bare address, as Google's own SDK takes it, or one that already names its API version."""
    base = base.rstrip("/")
    if not re.search(r"/v\d+(alpha|beta)?\d*(/|$)", base):
        base += "/v1beta"
    return f"{base}/models/{model}:generateContent"


def picture_in(answer):
    """The edited picture in the API's answer as (bytes, extension), or None."""
    candidate = (answer.get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    images = [part["inlineData"] for part in parts if "inlineData" in part and not part.get("thought")]
    if images:
        return base64.b64decode(images[-1]["data"]), EXTENSIONS.get(images[-1].get("mimeType"), "png")
    return None


def ask_model(prompt, png, model, key):
    """Have the model edit one picture; returns (bytes, extension). Tries again when the API is busy."""
    settings = {"aspectRatio": "3:2", "imageSize": "2K"}
    if model.startswith("gemini-nano-banana-3"):
        settings["background"] = "OPAQUE"  # the older models don't have this field
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(png).decode()}},
                ],
            }
        ],
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": settings},
    }
    request = urllib.request.Request(
        endpoint(os.environ.get("GOOGLE_GEMINI_BASE_URL") or API, model),
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": key, "User-Agent": "banana-audio"},
    )
    for wait in (*RETRY_AFTER, None):
        try:
            with urllib.request.urlopen(request, timeout=300) as reply:
                answer = json.load(reply)
            picture = picture_in(answer)
            if picture:
                return picture
            reason = (
                (answer.get("candidates") or [{}])[0].get("finishReason")
                or answer.get("promptFeedback")
                or answer.get("error")
            )
            problem = f"no picture came back ({reason})"
        except urllib.error.HTTPError as error:
            text = error.read().decode(errors="replace")
            try:
                text = json.loads(text)["error"]["message"]
            except (ValueError, KeyError, TypeError):
                pass
            problem = f"HTTP {error.code}: {text.strip()[:400]}"
            if error.code != 429 and error.code < 500:
                break
        except (OSError, http.client.HTTPException) as error:
            problem = str(error) or type(error).__name__
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            problem = f"the answer can't be read ({type(error).__name__}: {error})"
        if wait is None:
            break
        print(f"{problem.split('. ')[0][:100]}; trying again in {wait} s", file=sys.stderr)
        time.sleep(wait)
    raise RuntimeError(problem)


# ---------- from the edited pictures to a gain ----------


@dataclass
class Picture:
    first: int  # its first frame, counted from the start of the span's grid
    before: np.ndarray  # what was sent, in dB
    name: str  # <name>.png is sent, <name>.edit1.jpg comes back


@dataclass
class Checks:
    """What the edits of a span give away about themselves."""

    drift: list[float] = field(default_factory=list)  # of each edit: how much darker or brighter it is all over, in dB
    louder: list[float] = field(default_factory=list)  # of each edit: the share of loud spots that came back louder
    faint: list[bool] = field(default_factory=list)  # of each edit: is it all but black?
    alike: list[float] = field(default_factory=list)  # of each picture: how alike its edits are


@dataclass
class Span:
    start: float  # s, what the user asked for
    end: float
    t0: float  # s, where its grid of frames begins
    frames: int
    prompt: str
    pictures: list[Picture] = field(default_factory=list)
    silent: bool = False  # nothing to keep here: no pictures, no model


def picture_start(start, end, total):
    """Where the (first) picture of a span begins: around a short span, at the start of a long one."""
    at = (start + end) / 2 - PICTURE_SECONDS / 2 if end - start <= PICTURE_SECONDS - 0.5 else start
    return max(0.0, min(at, total - PICTURE_SECONDS))


def window_starts(frames):
    """First frames of the pictures that cover `frames`: evenly spread, the last one ending with the span."""
    count = max(int(np.ceil((frames - OVERLAP) / (COLS - OVERLAP))), 1)
    return [round(i * (frames - COLS) / (count - 1)) for i in range(count)] if count > 1 else [0]


def plan_span(x24, total, start, end, silent, args, folder):
    """Draw the pictures for one span and write each next to its prompt."""
    if silent:
        return Span(start, end, start, 0, "", silent=True)
    t0 = picture_start(start, end, total)
    frames = max(int(np.ceil((end - t0) * RATE / HOP)) + 1, 2)
    firsts = window_starts(frames)
    share = None  # where in the picture a short span lies; a longer one fills its pictures
    if len(firsts) == 1 and end - start < 0.9 * min(PICTURE_SECONDS, total):
        share = (start - t0) / PICTURE_SECONDS, (end - t0) / PICTURE_SECONDS
    span = Span(start, end, t0, frames, build_prompt(args.what, args.keep, args.hz, share))
    for first in firsts:
        at = t0 + first * HOP / RATE
        loudness = spectrum(x24, at, COLS)
        before = to_db(loudness, loudness.max() or 1)
        image = np.repeat(np.repeat(to_grey(before), 2, 0), 2, 1)
        # The name changes with the picture, the prompt and the model, so an edit can never be taken for another one.
        tag = hashlib.sha256(
            image.tobytes() + f"{span.prompt}|{'' if args.by_hand else args.model}".encode()
        ).hexdigest()[:8]
        name = f"{at:.2f}s-{tag}"
        save_png(folder / f"{name}.png", image)
        (folder / f"{name}.txt").write_text(span.prompt + "\n", encoding="utf-8")
        span.pictures.append(Picture(first, before, name))
    return span


def edited_file(folder, picture, take):
    return next(
        (
            path
            for ext in ("png", "jpg", "jpeg", "webp")
            if (path := folder / f"{picture.name}.edit{take}.{ext}").is_file()
        ),
        None,
    )


def brightness_drift(edited, before):
    """How much darker or brighter the model drew what it left alone: the commonest change among the loud spots.

    A median would count the erased sound too, and undo the erasing whenever that sound is the loudest in the picture.
    For the same reason nothing below -16 dB counts at first. Only if that leaves nothing, the model drew the whole
    picture much darker, and the search goes on further down, unless the picture is all but black.
    """
    for lowest in (-16, -45) if edited.max() > FAINT else (-16,):
        for floor in (-30, -45, -60):
            change = (edited - before)[(before > floor) & (edited > FLOOR + 3)]
            change = change[(change > lowest) & (change < 6)]
            if change.size > 300:
                counts, edges = np.histogram(change, bins=np.arange(lowest, 6.01, 0.5))
                return float(edges[np.convolve(counts, [1, 2, 1], "same").argmax()] + 0.25)
    return 0.0


def likeness(edits):
    """How alike the edits of one picture are: the lowest correlation between two of them, 1 = the same.

    A sound that is there comes back alike every time. What the model makes up comes out differently each time.
    """
    if max(edited.max() for edited in edits) < -45:
        return 1.0  # all of them are black
    shown = [np.clip(edited - edited.max(), -40, 0).ravel() for edited in edits]
    shown = [(v - v.mean()) / (np.linalg.norm(v - v.mean()) + 1e-9) for v in shown]
    return min((float(a @ b) for a, b in itertools.combinations(shown, 2)), default=1.0)


def gain_of(span, folder, takes):
    """The gain for a span in dB (ROWS x frames), which of its spots are loud, and what speaks against the edits.

    Erasing never makes a spot louder, so a high share of louder spots means that the model redrew the picture.
    """
    gain, weight = np.zeros((ROWS, span.frames)), np.zeros(span.frames)
    loud, checks = np.zeros((ROWS, span.frames), bool), Checks()
    fade = np.linspace(0, 1, OVERLAP + 2)[1:-1]
    for i, picture in enumerate(span.pictures):
        masks = []
        edits = [load_edited(edited_file(folder, picture, take)) for take in range(1, takes + 1)]
        checks.alike.append(likeness(edits))
        for edited in edits:
            drift = brightness_drift(edited, picture.before)
            checks.drift.append(drift)
            checks.faint.append(bool(edited.max() <= FAINT < picture.before.max()))
            change = edited - picture.before
            # Louder than what? In a picture that came back darker all over, lines drawn anew are darker, too. But allow
            # for 6 dB at most: where a noise fills the picture, the model darkens its parts differently.
            level = max(drift, -6.0)
            spots = picture.before > -45
            checks.louder.append(float((change[spots] - level > 6).mean()) if spots.any() else 0.0)
            mask = np.where(edited <= FLOOR + 3, DEEPEST, np.clip(change - drift, DEEPEST, 0))
            masks.append(
                np.where(picture.before <= FLOOR + 3, 0, mask)
            )  # what was black before is none of the model's doing
        ramp = np.ones(COLS)
        if i > 0:
            ramp[:OVERLAP] = fade
        if i < len(span.pictures) - 1:
            ramp[-OVERLAP:] = fade[::-1]
        n = min(COLS, span.frames - picture.first)
        here = slice(picture.first, picture.first + n)
        gain[:, here] += (np.mean(masks, 0) * ramp)[:, :n]
        weight[here] += ramp[:n]
        loud[:, here] |= picture.before[:, :n] > -30
    return gain / weight, loud, checks


def find_faults(span, checks, takes):
    """What rules the result out, as messages, and the edits that are to blame for it, as (picture, take)."""
    messages, blamed = [], []
    for i, picture in enumerate(span.pictures):
        start = span.t0 + picture.first * HOP / RATE
        where = f"{start:.1f}-{start + PICTURE_SECONDS:.1f} s"
        louder = checks.louder[i * takes : (i + 1) * takes]
        takes_to_blame = [take for take, share in enumerate(louder, 1) if share > REDRAWN]
        if takes_to_blame:
            messages.append(
                f"{where}: {100 * max(louder):.0f}% of the loud spots came back louder in an edit. Erasing can't do that: "
                "the model redrew the picture. If it happens again, use another model."
            )
        elif checks.alike[i] < ALIKE:  # which of them is wrong can't be told
            takes_to_blame = range(1, takes + 1)
            messages.append(
                f"{where}: the edits of this picture contradict each other, so the model made some of it up or left some "
                "of the sound in. If it happens again: where the unwanted sound is alone and there is nothing to keep, "
                "use --silence START:END instead of --at; elsewhere describe both sounds more exactly."
            )
        blamed += [(picture, take) for take in takes_to_blame]
    return messages, blamed


def band_limit(gain, hz):
    """Keep the gain only between the two frequencies, with soft edges of 150 Hz."""
    f = np.arange(ROWS) * RATE / N_FFT
    return gain * np.clip(np.minimum(f - hz[0], hz[1] - f) / 150 + 1, 0, 1)[:, None]


def apply_gain(x, rate, gain, span, quiet=(False, False)):
    """The span's samples with the gain applied: at full rate, in every channel, with the original phase.

    At both ends it fades from and to the original, or to silence where `quiet` says that silence lies next to it.
    """
    first, last = round(span.start * rate), min(round(span.end * rate), len(x))
    fade = min(int(0.01 * rate), (last - first) // 4)
    blend, beside = np.ones(last - first), np.ones(last - first)
    if first > 0:
        blend[:fade] = np.linspace(0, 1, fade)
    if last < len(x):
        blend[len(blend) - fade :] = np.linspace(1, 0, fade)
    silence = 10 ** (DEEPEST / 20)
    if quiet[0]:
        beside[:fade] = silence
    if quiet[1]:
        beside[len(beside) - fade :] = silence
    if span.silent:
        return (x[first:last] * (beside * (1 - blend) + silence * blend)[:, None]).astype(np.float32)

    n = 2 ** round(np.log2(N_FFT * rate / RATE))
    hop, lead = n // 4, 4
    count = int(np.ceil((last - first) / hop)) + 1 + 2 * lead

    # Where each frame and each frequency of this finer grid falls on the picture's grid, read off linearly.
    times = np.clip((np.arange(count) - lead) * hop + first, first, last) / rate - span.t0
    column = np.clip(times * RATE / HOP, 0, span.frames - 1)
    row = np.arange(n // 2 + 1) * rate / n / (RATE / N_FFT)
    c, r = np.minimum(column.astype(int), span.frames - 2), np.minimum(row.astype(int), ROWS - 2)
    part_c, part_r = column - c, np.minimum(row - r, 1)[:, None]
    over_time = gain[:, c] * (1 - part_c) + gain[:, c + 1] * part_c
    fine = over_time[r] * (1 - part_r) + over_time[r + 1] * part_r
    fine[row > ROWS - 1] = np.median(over_time[-43:], 0)  # above the picture: follow 11-12 kHz

    out = np.empty((last - first, x.shape[1]), np.float32)
    for channel in range(x.shape[1]):
        spectra = stft(x[:, channel], n, hop, first - lead * hop, count) * 10 ** (fine / 20)
        turned_down = istft(spectra, n, hop)[lead * hop + n // 2 :][: last - first]
        out[:, channel] = x[first:last, channel] * beside * (1 - blend) + turned_down * blend
    return out


# ---------- commands ----------


def parse_span(text):
    """'7:8.4' -> (7.0, 8.4); '12' -> (12.0, None)."""
    start, _, end = text.partition(":")
    try:
        start, end = float(start), float(end) if end else None
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r}: write START:END in seconds, e.g. 7:8.4") from None
    if end is not None and end - start < 0.1:
        raise argparse.ArgumentTypeError(f"{text!r}: the end has to come after the start")
    return start, end


def parse_band(text):
    try:
        low, high = (float(value) for value in text.split(":"))
        if 0 <= low < high:
            return low, high
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"{text!r}: write LOW:HIGH in Hz, e.g. 3000:9000")


def cmd_look(args):
    x = decode(args.audio, RATE, probe(args.audio)[1])
    total = len(x) / RATE
    if args.at and args.at[0] >= total:
        sys.exit(f"the recording ends at {total:.2f} s")
    t0, seconds, marks = 0.0, total, ()
    if args.at:
        start, end = args.at[0], min(args.at[1] or args.at[0], total)
        t0, seconds = picture_start(start, end, total), max(PICTURE_SECONDS, end - start)
        marks = (start, end) if args.at[1] else ()
    loudness = stretch(x, t0, seconds)
    default = Path(args.audio).with_suffix(f".look-{args.at[0]:g}s.png" if args.at else ".look.png")
    out = Path(args.output) if args.output else default
    save_png(out, labelled([("", to_db(loudness, loudness.max() or 1))], t0, seconds, 1024, marks))
    print(f"{out}  {t0:.2f}-{t0 + seconds:.2f} s of {total:.2f} s, 0-12 kHz")
    if not args.at and total > 1.5 * PICTURE_SECONDS:
        print(
            f"This is only the overview. Look again with --at near the sound ({PICTURE_SECONDS:.1f} s per picture) "
            "before you describe it."
        )


def get_edits(spans, folder, args):
    """Make sure that every picture has its edits. What is already there from an earlier, interrupted call is kept."""
    missing = [
        (span, picture, take)
        for span in spans
        for picture in span.pictures
        for take in range(1, args.takes + 1)
        if not edited_file(folder, picture, take)
    ]
    if not missing:
        return
    if args.by_hand:
        print(f"Edited pictures still missing in {folder}: {len(missing)}", file=sys.stderr)
        for _, picture, take in missing:
            print(
                f"  edit {picture.name}.png with the prompt in {picture.name}.txt, "
                f"save it as {picture.name}.edit{take}.png",
                file=sys.stderr,
            )
        sys.exit("Keep the picture's 3:2 frame (.jpg and .webp are fine too). Then run the same command again.")
    # Google's SDK prefers GOOGLE_API_KEY. Here the key the README names wins, or a Google key that happens to be set
    # for something else would be sent to the gateway in GOOGLE_GEMINI_BASE_URL.
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        sys.exit(
            "No API key. Set GEMINI_API_KEY (from https://aistudio.google.com/apikey), "
            "or add --by-hand and edit the pictures yourself."
        )
    print(
        f"edits to make: {len(missing)} (pictures: {sum(len(s.pictures) for s in spans)}, edits of each: {args.takes}), "
        f"{PARALLEL} at a time",
        file=sys.stderr,
    )

    def edit(job):
        span, picture, take = job
        try:
            data, extension = ask_model(span.prompt, (folder / f"{picture.name}.png").read_bytes(), args.model, key)
        except RuntimeError as error:
            return str(error)
        part = folder / f"{picture.name}.edit{take}.part"
        part.write_bytes(data)
        part.replace(folder / f"{picture.name}.edit{take}.{extension}")
        return None

    with ThreadPoolExecutor(PARALLEL) as pool:
        problems = [problem for problem in pool.map(edit, missing) if problem]
    if problems:
        reason = f"{len(problems)} of {len(missing)} edits failed: {problems[0]}"
        if len(problems) < len(missing):
            reason += f"\nThe others are kept in {folder}; run the same command again to go on from there."
        sys.exit(reason)


def clean_up(folder, spans):
    """Delete this call's pictures, and the folder if nothing else is in it."""
    for span in spans:
        for picture in span.pictures:
            for file in folder.glob(f"{picture.name}.*"):
                file.unlink()
    if not any(folder.iterdir()):
        folder.rmdir()


def cmd_erase(args):
    source, out = Path(args.audio), Path(args.output)
    if out.suffix.lower() != ".wav":
        sys.exit("give a .wav file as the output")
    if out.resolve() == source.resolve():
        sys.exit("give another output file; the original is needed for the comparison")
    args.takes = args.takes or (1 if args.by_hand else 2)
    rate, channels = probe(source)
    x, x24 = decode(source, rate, channels), decode(source, RATE, channels)
    total = len(x) / rate
    edit, silence = args.at or [], args.silence or []
    if not edit and not silence:
        if total > PICTURE_SECONDS:
            sys.exit(
                f"the recording is {total:.1f} s long; say where the sound is with --at START:END (once for each place)"
            )
        edit = [(0.0, total)]
    if any(end is None for _, end in edit + silence):
        sys.exit("--at and --silence need a start and an end here, e.g. --at 7:8.4")
    if edit and not args.what:
        sys.exit("say how the unwanted sound looks in the picture with --what")
    # `look` rounds the length, so an end that is all but the end of the recording means the end.
    asked = sorted(
        (0.0 if s < 0.05 else s, total if e > total - 0.05 else e, kind is silence)
        for kind in (edit, silence)
        for s, e in kind
    )
    if any(e - s < 0.1 for s, e, _ in asked) or any(a[1] > b[0] for a, b in itertools.pairwise(asked)):
        spans = ", ".join(f"{s:g}:{e:g}" for s, e, _ in asked)
        sys.exit(f"the spans have to lie inside the recording ({total:.2f} s) and must not overlap: {spans}")
    if sum(e - s for s, e, silent in asked if not silent) > MAX_SECONDS:
        sys.exit(f"at most {MAX_SECONDS:.0f} s per call; erase only where the sound is")

    out.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(args.pictures) if args.pictures else out.with_suffix(".pictures")
    folder.mkdir(parents=True, exist_ok=True)
    spans = [plan_span(x24, total, *span, args, folder) for span in asked]
    get_edits(spans, folder, args)

    kept, removed, notes, faults, blamed, done = [], [], [], [], [], 0
    for k, span in enumerate(spans):
        # Where two spans touch and one of them is silent, the other must not fade back to the original in between.
        before, after = (spans[i] if 0 <= i < len(spans) else None for i in (k - 1, k + 1))
        quiet = (
            before is not None and before.end >= span.start - 1e-6 and (before.silent or span.silent),
            after is not None and after.start <= span.end + 1e-6 and (after.silent or span.silent),
        )
        gain = None
        if not span.silent:
            gain, loud, checks = gain_of(span, folder, args.takes)
            messages, edits = find_faults(span, checks, args.takes)
            faults += messages
            blamed += edits
        now = np.arange(span.frames) * HOP / RATE + span.t0
        here = (now >= span.start) & (now <= span.end)
        if args.hz and not span.silent:
            limited = band_limit(gain, args.hz)
            all_of_it, outside = (float(-(g * loud)[:, here].sum()) for g in (gain, gain - limited))
            if outside > 0.15 * all_of_it:
                notes.append(
                    f"{span.start:g} s: {100 * outside / all_of_it:.0f}% of what the model erased lies outside --hz "
                    "and was kept. "
                    "If the sound reaches there, widen it."
                )
            gain = limited
        new = apply_gain(x, rate, gain, span, quiet)
        i, j = round(span.start * rate), round(span.start * rate) + len(new)
        old = x[i:j]
        kept += [x[done:i], new]
        removed += [np.zeros((i - done, channels), np.float32), old - new]
        done = j
        if span.silent:
            print(f"{span.start:.2f}-{span.end:.2f} s  silenced")
            continue

        spots = gain[:, here][loud[:, here]]
        changed = 100 * float((spots < -6).mean()) if spots.size else 0.0
        level = 10 * np.log10(((old - new) ** 2).mean() + 1e-12) - 10 * np.log10((old**2).mean() + 1e-12)
        print(
            f"{span.start:.2f}-{span.end:.2f} s  {changed:.0f}% of the loud spots turned down; "
            f"what came out is {level:+.1f} dB next to the whole; "
            f"brightness drift {min(checks.drift):+.1f} to {max(checks.drift):+.1f} dB"
        )
        if changed < 5:
            notes.append(
                f"{span.start:g} s: little of the loud part changed. Right for a faint or small sound. If AFTER still "
                "shows it, describe its strokes and their place more exactly."
            )
        if any(checks.faint):
            notes.append(
                f"{span.start:g} s: one edit came back all but black, so everything in that picture was turned down. "
                "That is right only if there was nothing to keep."
            )
        if min(checks.drift) < -5:
            notes.append(
                f"{span.start:g} s: one edit came back {-min(checks.drift):.0f} dB darker all over, as happens when a noise "
                "fills the picture. The correction for that can let some of the noise back in: look in AFTER for a rest "
                "of it around the kept sound. (Only an even hiss? Then a denoiser does better, e.g. ffmpeg's afftdn.)"
            )
    kept.append(x[done:])
    removed.append(np.zeros((len(x) - done, channels), np.float32))
    rest = out.with_suffix(".removed.wav")
    write_wav(out, kept, rate)
    write_wav(rest, removed, rate)
    print(f"{out}\n{rest}")

    for span in spans:
        t0, t1 = max(span.start - 1.5, 0), min(span.end + 1.5, total)
        before = stretch(x24, t0, t1 - t0)
        margin = min(t0, 0.5)  # read a little more than is shown, or the cut would draw a line at the edges
        shown = [before] + [
            stretch(decode(path, RATE, channels, t0 - margin, t1 - t0 + 1), margin, t1 - t0) for path in (out, rest)
        ]
        check = out.with_suffix(".check.png" if len(spans) == 1 else f".check-{span.start:g}s.png")
        panels = [(title, to_db(one, before.max() or 1)) for title, one in zip(("BEFORE", "AFTER", "REMOVED"), shown)]
        save_png(check, labelled(panels, t0, t1 - t0, 420, (span.start, span.end)))
        print(check)
    sys.stdout.flush()  # or in a log the warnings would come before the result they are about
    for note in notes:
        print("NOTE " + note, file=sys.stderr)
    if faults:
        for fault in faults:
            print("REJECTED " + fault, file=sys.stderr)
        files = [edited_file(folder, picture, take) for picture, take in blamed]
        if args.by_hand:
            advice = f"Edit again: {', '.join(file.name for file in files)}"
        elif any(any(folder.glob(f"{picture.name}.rejected*")) for picture, _ in blamed):
            advice = "The same command has been rejected before, so change it first, as said above."
        else:
            advice = (
                f"Run the same command again: only the edits in question are made anew ({len(files)}); the others are "
                f"kept in {folder}."
            )
        if not args.by_hand:
            for file in files:
                file.replace(file.with_name(re.sub(r"\.edit(\d+)\.", r".rejected\1.", file.name)))
        print(f"Don't use {out}. {advice}", file=sys.stderr)
        sys.exit(REJECTED)
    if not args.pictures and not args.by_hand:
        clean_up(folder, spans)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    look = commands.add_parser("look", help="draw the recording, or 8.2 s of it with --at")
    look.add_argument("audio", help="any audio or video file that ffmpeg reads")
    look.add_argument(
        "--at",
        type=parse_span,
        metavar="S or S:E",
        help="a close-up around this second, or the stretch that erase --at S:E sends",
    )
    look.add_argument("-o", "--output", help="default: next to the input, .look.png or .look-12s.png")
    look.set_defaults(func=cmd_look)

    erase = commands.add_parser("erase", help="erase one described sound")
    erase.add_argument("audio", help="any audio or video file that ffmpeg reads")
    erase.add_argument("-o", "--output", required=True, help=".wav; has the input's sample rate, channels and length")
    erase.add_argument(
        "--at",
        type=parse_span,
        action="append",
        metavar="S:E",
        help=f"where the sound is, in seconds; once for each place, at most {MAX_SECONDS:.0f} s together. "
        f"Not needed if the recording is no longer than {PICTURE_SECONDS:.1f} s",
    )
    erase.add_argument(
        "--silence",
        type=parse_span,
        action="append",
        metavar="S:E",
        help="where the unwanted sound is alone and there is nothing to keep: silence it, without the model. "
        "May touch a span of --at",
    )
    erase.add_argument("--what", help="how the unwanted sound LOOKS in the picture; needed unless all is --silence")
    erase.add_argument(
        "--keep",
        default="stacks of thin lines near the bottom that bend and slope (the voice), "
        "and broad soft full-height vertical bands (its consonants)",
        help="how the wanted sound looks (default: a voice)",
    )
    erase.add_argument(
        "--hz", type=parse_band, metavar="LOW:HIGH", help="leave every other pitch untouched; be generous"
    )
    erase.add_argument(
        "--takes", type=int, choices=range(1, 6), help="edits per picture, averaged (default 2; 1 with --by-hand)"
    )
    erase.add_argument("--model", default=MODEL, help=f"another Gemini image model (default {MODEL})")
    erase.add_argument(
        "--by-hand",
        action="store_true",
        help="don't call a model: write the pictures and prompts, and go on once you have edited them",
    )
    erase.add_argument(
        "--pictures",
        metavar="DIR",
        help="keep the pictures here. Otherwise they are deleted once all went well, unless you edited them by hand",
    )
    erase.set_defaults(func=cmd_erase)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
