# banana-audio

**English** · [简体中文](docs/README.zh-CN.md) · [繁體中文](docs/README.zh-TW.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Español](docs/README.es.md) · [Français](docs/README.fr.md) · [Deutsch](docs/README.de.md) · [Português](docs/README.pt-BR.md) · [Русский](docs/README.ru.md)

Erase one particular sound from a recording (applause and cheering, a chime, bird calls, footsteps) and keep everything else.

A spectrogram shows sound as a picture. You say what the unwanted sound looks like in that picture, Google's image model Nano Banana 3 erases it there, and the edited picture is then used as a mask on your original recording. No sound is generated, and the picture is never turned back into audio: the recording is only turned down where the picture went dark, and everything outside the spans you name stays exactly as it was.

![Before, after, and what was removed](examples/check.png)

*The applause and cheering in Kennedy's "We choose to go to the Moon" (1962). They are in the original recording; nothing was mixed in. Top: as recorded. Middle: after. Bottom: what was taken out. [Play it with sound](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) or [download it](examples/demo.mp4).*

It is an agent skill (for Claude Code, Codex, Antigravity and other agents that read `SKILL.md`) and a plain command-line tool.

## What it is good for

Taking out **one** sound and keeping the others. Where that one lies over the voice, the voice [loses something, too](#what-the-voice-loses). If only the voice should be left, use an AI speech denoiser such as [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet): it is free, runs on your own machine, and takes out everything but the voice.

The scores say how close the result is to the clean recording, in dB (SI-SDR, higher is better), for a voice with a sound mixed in. The classic denoisers (ffmpeg's `afftdn` and the Python package `noisereduce`) ran at the setting that scored best, DeepFilterNet 3 at its default.

| Recording | Sound over the voice | Untouched | banana-audio | Best classic denoiser | DeepFilterNet 3 |
|---|---|---|---|---|---|
| Stadium | A crowd clapping and cheering, as loud as the voice | 1.4 | **7.0** | 4.7 | 5.5 |
| Stadium | A chime, three times | 7.2 | **18.3** | 7.2 | 10.8 |
| Narration | A bell | 3.0 | 12.6 | 3.4 | **13.7** |
| Narration | A bell 6 dB louder than the voice | −6.0 | 9.3 | −6.0 | **11.7** |
| Narration | Bird calls | 3.0 | 15.5 | 3.1 | **17.3** |
| Narration | Footsteps | 3.0 | 11.5 | 7.0 | **17.4** |
| Narration | A ticking clock | 6.0 | 8.6 | 7.0 | **11.6** |
| Narration | White noise | 8.0 | 13.0 | 14.0 | **14.5** |

The stadium recording (Kennedy's speech) has a background that is meant to stay. DeepFilterNet takes it out as well: between the words it falls from −37 to −88 dB, while banana-audio leaves it as it is. The narration has nothing behind the voice, and there DeepFilterNet is ahead every time.

For the crowd, noise from other moments of the speech was laid over three stretches without any, and each was cleaned three times; the score is the mean. The other rows are one recording each, so take them as a rough guide. Runs differ, too, sometimes a lot: the chime's score is the mean of four runs, from 18.0 to 19.1; the louder bell scored 9.3 in the first run, which the table shows, and 4.1 in a second. The chime's files are in [`examples/`](examples), the narration is not in this repository.

It is also the wrong tool for music or other people's talk under a voice (use a stem separator), and for adding or restoring a sound: when asked to fill a gap, the model drew speech that was never said. Several speakers, sirens and wind are untested.

### What the voice loses

Where the unwanted sound lies over the voice, turning it down takes some of the voice along. In the tests, this much of the voice's energy was gone (3 dB means half of it):

| Sound over the voice | 1-4 kHz | 4-12 kHz (highs) |
|---|---|---|
| Bird calls, footsteps, a ticking clock | 0.4 to 1.5 dB | 0.3 to 2.2 dB |
| A chime | 0.3 to 0.6 dB | 1.5 to 1.6 dB \* |
| A bell | 1.9 dB | 0.6 dB |
| A bell 6 dB louder than the voice | 3.5 dB | 3.2 to 6.3 dB |
| A crowd clapping and cheering, as loud as the voice | 5.0 dB on average (3.4 to 6.8) | 2.5 dB on average (0.5 to 4.7) \* |
| White noise | 2.9 dB | 11.1 dB |

\* Only up to 5 kHz, where the voice ends in the stadium recording. What applause does to the highs of a modern recording is untested.

The louder the unwanted sound is and the more of the picture it fills, the more the voice loses. Below 1 kHz it was 2 dB at most. These are averages over the whole stretch that was cleaned; single consonants can lose much more. The figures are calculated, by turning down the clean recording of the voice in the same way; nobody has judged them by ear.

DeepFilterNet 3 was gentler with the narration's highs: it took 0.6 dB with the louder bell, 3.4 dB with white noise. If the highs matter more to you than getting rid of the last of the noise, add `--hz LOW:HIGH`: the tool then leaves all other pitches alone, and whatever of the unwanted sound lies there stays in, too.

## Install

You need [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (or Python 3.10+ with numpy) and a [Gemini API key](https://aistudio.google.com/apikey) with billing, because Google's image models have no free tier. [Without a key](#where-the-pictures-go) you can edit the pictures yourself.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

The installer (it needs Node.js) asks which agent the skill is for. Or install it as a plugin, with one line as well:

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

Then ask for it: *"Take the applause out of speech.wav."* The agent looks at the picture, describes the sound, erases it and checks the result.

## On the command line

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. Where is the sound, and what does it look like?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. Erase it: one --at for each place
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

You get `clean.wav`, `clean.removed.wav` with the sound that was taken out, and one picture per place with BEFORE, AFTER and REMOVED. If voice shows up in REMOVED, the edit took some of it.

The tool also checks itself. If the model redrew a picture, or if its two edits of one picture contradict each other, it rejects the result and ends with exit status 3. Run the same command again: only the doubtful edits are made anew.

Where the unwanted sound is alone, such as long applause between two sentences, write `--silence START:END` instead of `--at`. That stretch goes silent without the model, which costs nothing, and the model can't fill it with a voice that was never there.

**The description decides everything.** "Remove the birds" did nothing (3.0 → 3.1 dB); describing their strokes and their height took them out (→ 15.6 dB; here the clean recording's picture was at hand for the description). [SKILL.md](skills/banana-audio/SKILL.md) lists what common sounds look like. Write the description in English: everything here was tested that way.

## Where the pictures go

| You have | Set |
|---|---|
| A Gemini API key | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (its API key) and `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| A gateway that speaks the Gemini API | `GEMINI_API_KEY` (its key) and `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| No API | nothing: add `--by-hand`. The tool writes the pictures and the prompt and stops. Edit the pictures in any app, run the same command again, and it goes on from there |

`GOOGLE_API_KEY` is read only when `GEMINI_API_KEY` is not set.

- **Cost:** about 6 US cents per picture at Google's [prices](https://ai.google.dev/gemini-api/docs/pricing) of December 2026. Every picture is edited twice and averaged, so one short place costs about 12 cents, and the example above 24. If a run breaks off, its finished pictures are kept and the next run goes on from them.
- **Privacy:** a picture shows 8.2 seconds of your recording, and a spectrogram can be turned back into understandable speech. Don't send what you may not share.
- **Tested** on Linux, through Vertex AI and through a gateway. For the plain Gemini API no valid key was at hand: Google's server accepts the request's format, and the rest of that route has been run against a stand-in server.
- **Other models:** on the hardest of the three chimes (9.8 dB untouched, 17 to 19 with Nano Banana 3), one try with Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) gave 15.0. An edit made with a GPT image model gave 4.0: it redrew the picture and damaged the voice. The tool rejects such a picture.

## How it works

1. Each span becomes one or more greyscale pictures of 8.2 seconds and 0-12 kHz (24 kHz sound, 1024-point FFT, 80 dB from black to white).
2. Nano Banana 3 erases the described shape, twice.
3. The difference between the picture before and after, averaged over the two edits and corrected for shifts in overall brightness, says how many dB each spot is turned down. This gain is applied to the original at its full sample rate, in every channel, with the channel's own phase. Above 12 kHz it follows the gain at 11-12 kHz.

Long recordings are fine: only the 8.2-second pictures around your spans go to the model. Processing an hour of stereo took under a minute besides the model's time and used 3.5 GB of memory.

Turning the edited picture itself back into sound also works, but then the whole recording is artificial.

`uv run tests/test_offline.py` checks all of this without calling a model.

## Credits

- The idea is [rikard_io's](https://x.com/rikard_io/status/2130413584966365362): "Can you use Nano Banana 3 to edit audio? Yes! Should you? Probably not."
- The speech is in the public domain: the [sound](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) is from the John F. Kennedy Presidential Library, the [film](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv) in the demo from NASA. The chime is [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) by Qvantor, CC0; it was mixed in for the second example. The banana in the demo is from Google's [Noto Emoji](https://github.com/googlefonts/noto-emoji).
- Not affiliated with Google. [MIT license](LICENSE).
