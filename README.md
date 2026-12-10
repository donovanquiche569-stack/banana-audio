# banana-audio

**English** · [简体中文](docs/README.zh-CN.md) · [繁體中文](docs/README.zh-TW.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Español](docs/README.es.md) · [Français](docs/README.fr.md) · [Deutsch](docs/README.de.md) · [Português](docs/README.pt-BR.md) · [Русский](docs/README.ru.md)

Erase one particular sound from a recording (a bell, a chime, bird calls, footsteps) and keep the voice.

A spectrogram shows sound as a picture. You say what the unwanted sound looks like in that picture, Google's image model Nano Banana 3 erases it there, and the edited picture is then used as a mask on your original recording. No sound is generated, and the picture is never turned back into audio: the recording is only turned down where the picture went dark, and everything outside the spans you name stays exactly as it was.

![Before, after, and what was removed](examples/check.png)

*A chime, mixed in for this demo, rings over "We choose to go to the Moon" (Kennedy, 1962). Top: with the chime. Middle: after. Bottom: what was taken out. [Play it with sound](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4) or [download it](examples/demo.mp4).*

It is an agent skill (for Claude Code and other agents that read `SKILL.md`) and a plain command-line tool.

## What it is good for

The scores say how close the result is to the clean recording, in dB (SI-SDR, higher is better), for a voice with a sound mixed in. The ordinary denoisers (ffmpeg's `afftdn` and the Python package `noisereduce`) ran at the setting that scored best.

| Sound over the voice | Untouched | banana-audio | Best ordinary denoiser |
|---|---|---|---|
| A chime, three times (the example above) | 7.2 | **18.3** | 7.2 |
| A bell | 3.0 | **12.6** | 3.4 |
| A bell 6 dB louder than the voice | −6.0 | **9.3** | −6.0 |
| Bird calls | 3.0 | **15.5** | 3.1 |
| Footsteps | 3.0 | **11.5** | 7.0 |
| A ticking clock | 6.0 | **8.6** | 7.0 |
| White noise | 8.0 | 13.0 | **14.0** |

One recording per row, so take them as a rough guide. Runs differ a little, too: the chime's score is the mean of four runs, from 18.0 to 19.1, and the files in `examples/` are from the 19.1 run. The other recordings are not in this repository.

It is the wrong tool for an even hiss (use a denoiser), for music or other people's talk under a voice (use a stem separator), and for adding or restoring a sound: when asked to fill a gap, the model drew speech that was never said. Crowds, several speakers, sirens and wind are untested.

## Install

You need [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (or Python 3.10+ with numpy) and a [Gemini API key](https://aistudio.google.com/apikey) with billing, because Google's image models have no free tier. [Without a key](#where-the-pictures-go) you can edit the pictures yourself.

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

That is the place for Claude Code; other agents have their own skills folder. Then ask for it: *"Take the chime out of interview.wav."* The agent looks at the picture, describes the sound, erases it and checks the result.

## On the command line

```bash
cd ~/.claude/skills/banana-audio

# 1. Where is the sound, and what does it look like?
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. Erase it: one --at for each place
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

You get `clean.wav`, `clean.removed.wav` with the sound that was taken out, and one picture per place with BEFORE, AFTER and REMOVED. If voice shows up in REMOVED, the edit took some of it.

**The description decides everything.** "Remove the birds" did nothing (3.0 → 3.1 dB); describing their strokes and their height took them out (→ 15.6 dB; here the clean recording's picture was at hand for the description). [SKILL.md](SKILL.md) lists what common sounds look like. Write the description in English: everything here was tested that way.

## Where the pictures go

| You have | Set |
|---|---|
| A Gemini API key | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (its API key) and `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| A gateway that speaks the Gemini API | `GEMINI_API_KEY` (its key) and `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| No API | nothing: add `--by-hand`. The tool writes the pictures and the prompt and stops. Edit the pictures in any app, run the same command again, and it goes on from there |

`GOOGLE_API_KEY` is read only when `GEMINI_API_KEY` is not set.

- **Cost:** about 6 US cents per picture at Google's [prices](https://ai.google.dev/gemini-api/docs/pricing) of December 2026. Every picture is edited twice and averaged, so one short place costs about 12 cents. If a run breaks off, its finished pictures are kept and the next run goes on from them.
- **Privacy:** a picture shows 8.2 seconds of your recording, and a spectrogram can be turned back into understandable speech. Don't send what you may not share.
- **Tested** on Linux, through Vertex AI and through a gateway. For the plain Gemini API no valid key was at hand: Google's server accepts the request's format, and the rest of that route has been run against a stand-in server.
- **Other models:** on the hardest of the three chimes (9.8 dB untouched, 17 to 19 with Nano Banana 3), one try with Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) gave 15.0. An edit made with a GPT image model gave 4.0: it redrew the picture and damaged the voice. The tool warns when that happens.

## How it works

1. Each span becomes one or more greyscale pictures of 8.2 seconds and 0-12 kHz (24 kHz sound, 1024-point FFT, 80 dB from black to white).
2. Nano Banana 3 erases the described shape, twice.
3. The difference between the picture before and after, averaged over the two edits and corrected for shifts in overall brightness, says how many dB each spot is turned down. This gain is applied to the original at its full sample rate, in every channel, with the channel's own phase. Above 12 kHz it follows the gain at 11-12 kHz.

Long recordings are fine: only the 8.2-second pictures around your spans go to the model. Processing an hour of stereo took under a minute besides the model's time and used 3.5 GB of memory.

Turning the edited picture itself back into sound also works, but then the whole recording is artificial.

`uv run tests/test_offline.py` checks all of this without calling a model.

## Credits

- The idea is [rikard_io's](https://x.com/rikard_io/status/2130413584966365362): "Can you use Nano Banana 3 to edit audio? Yes! Should you? Probably not."
- The speech is in the [public domain](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) (John F. Kennedy Presidential Library). The chime is [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) by Qvantor, CC0; it was mixed in for this example.
- Not affiliated with Google. [MIT license](LICENSE).
