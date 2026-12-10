#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Checks everything but the model itself: `uv run tests/test_offline.py`. Needs ffmpeg, no key and no network.

The recording is made up here: hiss, a steady 500 Hz tone, and a burst of noise between 3 and 5 kHz that has to go.
Instead of the model, a few lines paint the burst black in the pictures, once by hand and once behind a stand-in server.
"""

import base64
import contextlib
import http.server
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).parents[1] / "skills/banana-audio/scripts/banana_audio.py"
spec = importlib.util.spec_from_file_location("banana_audio", SCRIPT)
tool = sys.modules["banana_audio"] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

BURSTS = ((4.0, 5.0), (11.0, 12.5))  # s


def band(x, rate, low, high):
    spectrum = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    spectrum[(f < low) | (f >= high)] = 0
    return np.fft.irfft(spectrum, len(x), axis=0)


def level(x):
    return 10 * np.log10((x**2).mean() + 1e-20)


def recording(rate, channels, seconds=20):
    """The burst is opposite in left and right, so a tool that looked at the mono mix would miss it."""
    rng = np.random.default_rng(1)
    t = np.arange(int(seconds * rate)) / rate
    x = 0.002 * rng.normal(size=(len(t), channels)) + 0.05 * np.sin(2 * np.pi * 500 * t)[:, None]
    noise = band(rng.normal(size=(len(t), 1)), rate, 3000, 5000)
    on = sum(((t >= a) & (t < b)).astype(float) for a, b in BURSTS)[:, None]
    return (x + 0.1 * noise / noise.std() * on * np.where(np.arange(channels) % 2, -1, 1)).astype(np.float32)


def paint(png, t0, louder=False, darker=0):
    """Do the model's work on one picture that starts at t0; the answer is a JPEG, as Google's is.

    With `louder` it draws a line of its own, with `darker` the whole picture comes back so many dB darker.
    """
    raw = tool.run(tool.FFMPEG + ["-i", "-", "-pix_fmt", "gray", "-f", "rawvideo", "-"], png)
    image = np.frombuffer(raw, np.uint8).reshape(2 * tool.ROWS, 2 * tool.COLS).copy()
    x = lambda s: int(np.clip((s - t0) / tool.PICTURE_SECONDS, 0, 1) * image.shape[1])
    y = lambda hz: int((1 - hz / 12000) * image.shape[0])
    for a, b in BURSTS:
        block = image[y(4800) : y(3200), x(a + 0.1) : x(b - 0.1)]
        assert block.size == 0 or block.mean() > 100, "the burst has to show in the picture"
        image[y(5100) : y(2900), x(a - 0.05) : x(b + 0.05)] = 0
    if louder:
        image[y(700) : y(300)] = 255
    image = np.clip(image - darker * 255 / -tool.FLOOR, 0, 255).astype(np.uint8)
    return tool.run(
        tool.FFMPEG
        + [
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-s",
            f"{image.shape[1]}x{image.shape[0]}",
            "-i",
            "-",
            "-c:v",
            "mjpeg",
            "-q:v",
            "2",
            "-f",
            "image2pipe",
            "-",
        ],
        image.tobytes(),
    )


def call(*args):
    """Run the tool; returns (what it printed, why it stopped or None)."""
    out, sys.argv = io.StringIO(), ["banana_audio.py", *map(str, args)]
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            tool.main()
        except SystemExit as stop:
            return out.getvalue(), str(stop)
    return out.getvalue(), None


def check_result(source, out, places):
    rate, channels = tool.probe(source)
    before, after = (tool.decode(path, rate, channels).astype(float) for path in (source, out))
    removed = tool.decode(out.with_suffix(".removed.wav"), rate, channels)
    assert tool.probe(out) == (rate, channels) and len(after) == len(before), "rate, channels and length must stay"
    assert np.abs(after + removed - before).max() < 1e-6, "what is kept and what is removed must add up to the input"
    outside = np.ones(len(before), bool)
    for a, b in places:
        outside[int(a * rate) - 1 : int(b * rate) + 1] = False
    assert np.abs(after - before)[outside].max() < 2e-7, "nothing may change outside the spans"
    drop = []
    for a, b in BURSTS:
        if any(p <= a and b <= q for p, q in places):
            i, j = int((a + 0.1) * rate), int((b - 0.1) * rate)
            fade = np.hanning(j - i)[:, None]  # a hard cut would spread the burst over all pitches
            old, new = before[i:j] * fade, after[i:j] * fade
            drop.append(level(band(new, rate, 3200, 4800)) - level(band(old, rate, 3200, 4800)))
            assert drop[-1] < -30, f"the burst at {a} s only dropped by {drop[-1]:.1f} dB"
            tone = level(band(new, rate, 400, 600)) - level(band(old, rate, 400, 600))
            assert abs(tone) < 0.5, f"the tone under it changed by {tone:.1f} dB"
            hiss = [level(band(x, rate, 700, 2500)) for x in (new - old, old)]
            assert hiss[0] - hiss[1] < -15, (
                f"the hiss under it is off by {hiss[0] - hiss[1]:.1f} dB, so it moved or was redrawn"
            )
    return ", ".join(f"{d:.0f} dB" for d in drop)


def test_by_hand(folder):
    short, long = [(3.8, 5.2), (10.8, 12.7)], [(1.0, 18.0)]  # one picture for each span; one span with several pictures
    for rate, channels, kind, cases in (
        (48000, 2, "wav", (short, long)),
        (44100, 2, "flac", (short,)),
        (16000, 1, "wav", (long,)),
        (96000, 2, "flac", (short,)),
        (48000, 1, "m4a", (long,)),
    ):
        source = folder / f"{rate}-{channels}.{kind}"
        if kind == "wav":
            tool.write_wav(source, [recording(rate, channels)], rate)
        else:
            codec = ["-c:a", "aac", "-b:a", "256k"] if kind == "m4a" else ["-sample_fmt", "s32"]
            tool.run(
                tool.FFMPEG + ["-f", "f32le", "-ar", str(rate), "-ac", str(channels), "-i", "-", *codec, str(source)],
                recording(rate, channels).tobytes(),
            )
        for places in cases:
            out = folder / f"{rate}-{channels}-{kind}-{len(places)}.wav"
            args = [
                "erase",
                source,
                "-o",
                out,
                "--what",
                "a bright block",
                "--by-hand",
                *[v for a, b in places for v in ("--at", f"{a}:{b}")],
            ]
            printed, stopped = call(*args)
            assert stopped and "run the same command again" in stopped and not out.exists()
            pictures = [p for p in out.with_suffix(".pictures").glob("*.png")]
            assert len(pictures) == (2 if len(places) == 2 else 3), len(pictures)
            for picture in pictures:
                assert "a bright block" in picture.with_name(picture.name[:-4] + ".txt").read_text()
                picture.with_name(picture.name[:-4] + ".edit1.jpg").write_bytes(
                    paint(picture.read_bytes(), float(picture.name.split("s-")[0]))
                )
            printed, stopped = call(*args)
            assert stopped is None, stopped
            assert len(pictures) == len(list(out.with_suffix(".pictures").glob("*.edit1.jpg"))), (
                "hand-made edits must not be deleted"
            )
            print(
                f"  by hand: {rate} Hz x{channels} {kind}, {len(places)} span(s): {check_result(source, out, places)}"
            )


class StandIn(http.server.BaseHTTPRequestHandler):
    """Answers like Google's API. `plan` says what it does with each request in turn."""

    plan, seen = [], []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.seen.append((self.path, self.headers["x-goog-api-key"], body))
        step = self.plan.pop(0) if self.plan else "ok"
        text, picture = (part for part in body["contents"][0]["parts"])
        if step == "busy":
            return self.reply(429, {"error": {"code": 429, "message": "Resource exhausted"}})
        if step == "bad key":
            return self.reply(400, {"error": {"code": 400, "message": "API key not valid."}})
        if step == "refused":
            return self.reply(200, {"candidates": [{"finishReason": "IMAGE_SAFETY"}]})
        png = base64.b64decode(picture["inlineData"]["data"])
        t0 = next(a["t0"] for a in self.server.pictures if a["png"] == png)
        draft = {
            "thought": True,
            "inlineData": {"mimeType": "image/png", "data": base64.b64encode(b"a draft, not the answer").decode()},
        }
        edited = {
            "inlineData": {
                "mimeType": "image/jpeg",
                "data": base64.b64encode(paint(png, t0, step == "redraw")).decode(),
            }
        }
        self.reply(
            200,
            {
                "candidates": [
                    {"finishReason": "STOP", "content": {"role": "model", "parts": [draft, {"text": "Done."}, edited]}}
                ]
            },
        )

    def reply(self, code, answer):
        data = json.dumps(answer).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def test_api(folder):
    source, out = folder / "api.wav", folder / "api_clean.wav"
    tool.write_wav(source, [recording(48000, 2)], 48000)
    places = [(3.8, 5.2), (10.8, 12.7)]
    args = [
        "erase",
        source,
        "-o",
        out,
        "--what",
        "a bright block",
        *[v for a, b in places for v in ("--at", f"{a}:{b}")],
    ]
    pictures = out.with_suffix(".pictures")

    for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_GEMINI_BASE_URL"):
        os.environ.pop(name, None)
    printed, stopped = call(*args)
    assert "GEMINI_API_KEY" in stopped, "without a key it must say which one is missing"

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    server.pictures = [{"png": p.read_bytes(), "t0": float(p.name.split("s-")[0])} for p in pictures.glob("*.png")]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}"
    os.environ.update(GEMINI_API_KEY="secret-key", GOOGLE_API_KEY="for-something-else", GOOGLE_GEMINI_BASE_URL=address)
    tool.RETRY_AFTER, tool.PARALLEL = (0, 0, 0), 1

    StandIn.plan = ["bad key"] * 4
    printed, stopped = call(*args)
    assert "API key not valid" in stopped and len(StandIn.seen) == 4, "a wrong key must not be tried again"
    path, key, body = StandIn.seen[0]
    assert path == "/v1beta/models/gemini-nano-banana-3:generateContent" and key == "secret-key"
    assert body["generationConfig"]["imageConfig"] == {"aspectRatio": "3:2", "imageSize": "2K", "background": "OPAQUE"}

    StandIn.plan, StandIn.seen[:] = ["busy", "refused", "ok", "ok"] + ["busy"] * 8, []
    printed, stopped = call(*args)
    assert "2 of 4 edits failed" in stopped and "Resource exhausted" in stopped, stopped
    assert len(list(pictures.glob("*.edit*"))) == 2, "finished edits must be kept"

    StandIn.plan, StandIn.seen[:] = [], []
    printed, stopped = call(*args)
    assert stopped is None, stopped
    assert len(StandIn.seen) == 2, "only the missing edits may be asked for again"
    assert not pictures.exists(), "the pictures must be gone after success"
    assert "secret-key" not in printed
    print(f"  stand-in server: {check_result(source, out, places)}; busy, refused and resumed calls behave")

    StandIn.plan, StandIn.seen[:] = ["ok", "redraw", "ok", "ok"], []
    printed, stopped = call(*args)
    assert stopped == str(tool.REJECTED) and "redrew the picture" in printed, "a redrawn picture must be rejected"
    assert "Don't use" in printed and out.exists() and out.with_suffix(".check-3.8s.png").exists()
    names = [p.name for p in pictures.iterdir()]
    assert sum(".edit" in name for name in names) == 3 and sum(".rejected2." in name for name in names) == 1, names
    assert "Run the same command again" in printed
    StandIn.plan, StandIn.seen[:] = ["redraw"], []
    printed, stopped = call(*args)
    assert stopped == str(tool.REJECTED) and len(StandIn.seen) == 1, "only the rejected edit may be made anew"
    assert "rejected before" in printed and "same command again" not in printed, "nobody should try for ever"
    StandIn.seen.clear()
    printed, stopped = call(*args)
    assert stopped is None and len(StandIn.seen) == 1 and "REJECTED" not in printed, stopped
    assert not pictures.exists()
    print(
        f"  a redrawn picture is rejected; the same call again makes only that one anew: {check_result(source, out, places)}"
    )
    server.shutdown()

    google, vertex = (
        "https://generativelanguage.googleapis.com",
        "https://aiplatform.googleapis.com/v1/projects/p/locations/global/publishers/google",
    )
    assert (
        tool.endpoint(google, "m")
        == tool.endpoint(google + "/", "m")
        == tool.endpoint(google + "/v1beta", "m")
        == google + "/v1beta/models/m:generateContent"
    )
    assert tool.endpoint(vertex, "m") == vertex + "/models/m:generateContent"
    assert tool.endpoint("https://host/gemini", "m") == "https://host/gemini/v1beta/models/m:generateContent"


def test_noise_everywhere(folder):
    """A crowd fills the whole picture. It comes back about 14 dB darker, the voice 5 dB: an edit, not a redraw."""
    rng = np.random.default_rng(1)
    before = rng.normal(-30, 3, (tool.ROWS, tool.COLS))
    voice, new = np.zeros_like(before, bool), np.zeros_like(before, bool)
    voice[10:122:4, 100:500] = new[12:124:4, 100:500] = True
    before[voice] = -5
    edit = np.where(voice, before + rng.normal(-5, 3, before.shape), before + rng.normal(-14, 6, before.shape))
    for name, after, redrawn in (("edit", edit, False), ("redraw", np.where(new, -10, edit), True)):
        tool.save_png(folder / f"{name}.edit1.png", np.repeat(np.repeat(tool.to_grey(after), 2, 0), 2, 1))
        span = tool.Span(0.0, 8.0, 0.0, tool.COLS, "", [tool.Picture(0, before, name)])
        gain, _, checks = tool.gain_of(span, folder, 1)
        assert checks.drift[0] < -10, "here the commonest change is the crowd's"
        assert gain[voice].mean() > -1, "the voice must not be turned down"
        assert bool(tool.find_faults(span, checks, 1)[1]) == redrawn, (name, checks)
    print("  noise over the whole picture: an edit passes, lines drawn anew are reported")


def test_dark_edit(folder):
    """The model may draw the whole picture much darker. That must not turn the wanted sound down unnoticed."""
    rate = 48000
    source, out = folder / "dark.wav", folder / "dark_clean.wav"
    tool.write_wav(source, [recording(rate, 1)], rate)
    args = ["erase", source, "-o", out, "--at", "3:6", "--what", "x", "--by-hand"]
    call(*args)
    picture = next(out.with_suffix(".pictures").glob("*.png"))
    edit = picture.with_name(picture.name[:-4] + ".edit1.jpg")
    for darker in (10, 25):
        edit.write_bytes(paint(picture.read_bytes(), float(picture.name.split("s-")[0]), darker=darker))
        printed, stopped = call(*args)
        assert stopped is None, (darker, printed)
        before, after = (tool.decode(path, rate, 1).astype(float) for path in (source, out))
        rest = slice(int(5.2 * rate), int(5.8 * rate))  # within the span, next to the burst
        tone = level(band(after[rest], rate, 400, 600)) - level(band(before[rest], rate, 400, 600))
        assert abs(tone) < 1.5, f"{darker} dB darker: the tone that has to stay changed by {tone:.1f} dB"
        burst = slice(int(4.1 * rate), int(4.9 * rate))
        drop = level(band(after[burst], rate, 3200, 4800)) - level(band(before[burst], rate, 3200, 4800))
        assert drop < -30, f"{darker} dB darker: the burst only dropped by {drop:.1f} dB"
        assert "darker all over" in printed, "it has to be reported"
    for darker in (40, 100):  # now nothing can be told from it any more
        edit.write_bytes(paint(picture.read_bytes(), float(picture.name.split("s-")[0]), darker=darker))
        printed, stopped = call(*args)
        assert stopped is None and "all but black" in printed, (darker, printed)
    faint = np.full((tool.ROWS, tool.COLS), tool.FLOOR)
    faint[10:60] = -45  # the rest of a noise that was erased; it must not be turned up again
    assert tool.brightness_drift(faint, np.where(faint > tool.FLOOR, -5.0, tool.FLOOR)) == 0
    print("  an edit that is 10 or 25 dB darker all over is corrected, one that is all but black is reported")


def test_silence(folder):
    """Where there is nothing to keep, no model is asked, and the silence runs into a neighbouring span without a gap."""
    rate, (a, b) = 48000, BURSTS[0]
    source, out = folder / "s.wav", folder / "s_clean.wav"
    tool.write_wav(source, [recording(rate, 2)], rate)
    key = {name: os.environ.pop(name, None) for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY")}
    printed, stopped = call("erase", source, "-o", out, "--silence", f"{a}:{b}")
    os.environ.update({name: value for name, value in key.items() if value})
    assert stopped is None and "silenced" in printed and "NOTE" not in printed, (printed, stopped)
    assert not out.with_suffix(".pictures").exists()

    def parts(path):
        return [tool.decode(p, rate, 2).astype(float) for p in (source, path, path.with_suffix(".removed.wav"))]

    i, j = int(a * rate), int(b * rate)
    before, after, removed = parts(out)
    assert np.abs(after + removed - before).max() < 1e-6
    assert np.abs(after - before)[np.r_[: i - 1, j + 1 : len(before)]].max() < 2e-7, "only the span may change"
    drop = level(after[i + 600 : j - 600]) - level(before[i + 600 : j - 600])
    assert abs(drop - tool.DEEPEST) < 0.5, drop

    call("erase", source, "-o", out, "--silence", "0.02:0.5", "--silence", "19.5:19.98")
    before, after, _ = parts(out)
    for edge in (slice(0, 240), slice(-240, None)):
        assert level(after[edge]) - level(before[edge]) < -59, "the first and the last moment belong to it"

    joint = folder / "joint.wav"
    args = ["erase", source, "-o", joint, "--silence", f"{a}:4.6", "--at", f"4.6:{b}", "--what", "x", "--by-hand"]
    call(*args)
    for picture in joint.with_suffix(".pictures").glob("*.png"):
        edited = paint(picture.read_bytes(), float(picture.name.split("s-")[0]))
        picture.with_name(picture.name[:-4] + ".edit1.jpg").write_bytes(edited)
    _, stopped = call(*args)
    assert stopped is None, stopped
    before, after, _ = parts(joint)
    window = np.hanning(960)[:, None]
    for middle in (4.59, 4.60, 4.61):  # the burst must not flare up where the two spans meet
        k = int(middle * rate) - 480
        old, new = (level(band(x[k : k + 960] * window, rate, 3200, 4800)) for x in (before, after))
        assert new - old < -30, f"{new - old:.0f} dB at {middle} s"
    print(f"  silenced without a model: {drop:.0f} dB, and no gap towards the span next to it")


def test_made_up(folder):
    """Two edits that show different lines can't both be right."""
    rng = np.random.default_rng(1)
    edits = []
    for _ in range(2):
        edit = np.full((tool.ROWS, tool.COLS), tool.FLOOR)
        for start in range(0, 700, 70):
            edit[rng.integers(8, 14) * np.arange(1, 9), start : start + 60] = -10
        edits.append(edit)
    same = edits[0] + rng.normal(-4, 2, edits[0].shape)
    black = np.full_like(same, tool.FLOOR)
    assert tool.likeness([edits[0], same]) > tool.ALIKE > 0.5 > tool.likeness(edits)
    assert tool.likeness([edits[0], black]) < tool.ALIKE, "a sound that only one edit shows"
    assert tool.likeness([black, black]) == tool.likeness([edits[0]]) == 1

    pictures = [tool.Picture(0, np.full_like(same, -20.0), "fine"), tool.Picture(674, np.full_like(same, -20.0), "odd")]
    for picture, pair in zip(pictures, ([edits[0], same], edits)):
        for take, edit in enumerate(pair, 1):
            image = np.repeat(np.repeat(tool.to_grey(edit), 2, 0), 2, 1)
            tool.save_png(folder / f"{picture.name}.edit{take}.png", image)
    span = tool.Span(0.0, 15.0, 0.0, 674 + tool.COLS, "", pictures)
    messages, blamed = tool.find_faults(span, tool.gain_of(span, folder, 2)[2], 2)
    assert len(messages) == 1 and "contradict" in messages[0], messages
    assert [(picture.name, take) for picture, take in blamed] == [("odd", 1), ("odd", 2)], blamed
    print("  edits that contradict each other are rejected, those of the picture next to them are not")


def test_refusals(folder):
    source = folder / "r.wav"
    tool.write_wav(source, [recording(48000, 1)], 48000)
    out = folder / "r_clean.wav"
    for extra, words in (
        (["-o", out], "say where the sound is"),
        (["-o", source, "--at", "4:5"], "another output file"),
        (["-o", folder / "x.mp3", "--at", "4:5"], ".wav"),
        (["-o", out, "--at", "4:6", "--at", "5:7"], "must not overlap"),
        (["-o", out, "--at", "30:31"], "inside the recording"),
        (["-o", out, "--at", "4"], "a start and an end"),
        (["-o", out, "--silence", "4"], "a start and an end"),
        (["-o", out, "--at", "4:6", "--silence", "5:7"], "must not overlap"),
    ):
        printed, stopped = call("erase", source, "--what", "x", *extra)
        assert stopped and words in stopped, (extra, stopped)
    _, stopped = call("erase", source, "-o", out, "--at", "4:5")
    assert "--what" in stopped, stopped
    square = folder / "r_clean.pictures"
    call("erase", source, "-o", out, "--what", "x", "--at", "4:5", "--by-hand")
    picture = next(square.glob("*.png"))
    tool.save_png(picture.with_name(picture.name[:-4] + ".edit1.png"), np.zeros((512, 512), np.uint8))
    printed, stopped = call("erase", source, "-o", out, "--what", "x", "--at", "4:5", "--by-hand")
    assert "3:2 frame" in stopped, stopped
    printed, stopped = call("look", source, "--at", "3:6", "-o", folder / "look.png")
    assert stopped is None and (folder / "look.png").stat().st_size > 10000
    print("  wrong input is refused with a reason; look draws a picture")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        tests = [
            test_by_hand,
            test_api,
            test_dark_edit,
            test_silence,
            test_made_up,
            test_noise_everywhere,
            test_refusals,
        ]
        for test in tests:
            print(test.__name__)
            test(Path(name))
    print("all good")
