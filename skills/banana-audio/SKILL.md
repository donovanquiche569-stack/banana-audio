---
name: banana-audio
description: Erase one particular sound that lies over a recording (applause and cheering, a bell, a chime or beep, bird calls, footsteps, clock ticks) and keep the voice and everything else, by letting Google's image model Nano Banana 3 edit the recording's spectrogram picture. Use whenever the user wants a specific noise taken out of an interview, a speech, a field recording or a clip's sound, says that ordinary noise reduction did not help, or asks to process audio with Nano Banana or through a spectrogram (去掉录音里的掌声 / 欢呼声 / 铃声 / 鸟叫 / 提示音 / 脚步声, 只去掉某个声音, 降噪没用, 用 banana 处理音频, 频谱图改声音). It also says what to use instead when only the voice should be left, for an even hiss, music under a voice, adding a sound or cutting a word.
license: MIT
compatibility: Needs ffmpeg, uv (or Python 3.10+ with numpy), internet access and a Gemini API key with billing. Without a key the pictures can be edited by hand.
---

# banana-audio

A spectrogram shows a sound as a picture: time from left to right, pitch from bottom to top, brightness for loudness. A bell becomes a ladder of level lines, a bird call an arch, a clapping crowd a grey haze. An image model can erase such a shape when it is told what the shape looks like. The tool then uses the edited picture only as a mask: it turns the original recording down where the picture went dark, and never up. Nothing is generated, and everything outside the spans you name stays sample-identical.

```bash
A=scripts/banana_audio.py      # in this skill's folder; use the full path
uv run $A look  rec.wav                 # the whole recording: where is the sound?
uv run $A look  rec.wav --at 7:8.4      # the 8.2 s around it that the model will get, with dashes at 7 and 8.4 s: what does it look like?
uv run $A erase rec.wav -o rec_clean.wav --at 7:8.4 --at 9.5:10.9 --what "how it looks" [--keep "..."] [--hz 3000:9000]
uv run $A erase rec.wav -o rec_clean.wav --silence 20:31.5 --at 31.5:34 --what "how it looks"   # 11 s with nothing to keep, then the sound under a voice
```

It needs ffmpeg. `uv run` brings numpy along; without uv, any Python 3.10+ that has numpy works. Input is any audio or video file that ffmpeg reads. Output is a 24-bit `.wav` with the input's sample rate, channels and length. The [repository](https://github.com/donovanquiche569-stack/banana-audio) has the measured scores and the example recordings named below.

## Before the first call

- **Key:** `GEMINI_API_KEY`. If none is set, ask the user for one, or use `--by-hand` (below). `GOOGLE_GEMINI_BASE_URL` sends the calls to Vertex AI or another gateway; the [README](https://github.com/donovanquiche569-stack/banana-audio#where-the-pictures-go) has the addresses.
- **Cost:** about 6 US cents per edit and two edits per picture, so about 12 cents for one short place. Tell the user before a job with many places.
- **Privacy:** every picture shows 8.2 s of the recording and goes to the provider of the model, and a spectrogram can be turned back into understandable speech. Ask first if the recording may be confidential.

## Is this the right tool?

| The user wants | Use |
|---|---|
| One sound taken off a voice or a field recording, and everything else left as it is | this skill |
| Nothing but the voice: the room's own sound has to go as well | an AI speech denoiser such as [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet): free, on the user's own machine, and ahead of this skill on a voice from a silent studio ([scores](https://github.com/donovanquiche569-stack/banana-audio#what-it-is-good-for)). This skill can do it too, but say so before spending the user's money |
| An even hiss taken off | a denoiser, e.g. `ffmpeg -i in.wav -af afftdn=nr=30:nf=-35 out.wav` with `nf` near the noise floor (try −20 to −50). It beat this tool on white noise |
| Music or other people's talk taken from under a voice | a stem separator such as demucs. In the picture both look much like the wanted voice |
| A sound added | mix in a real recording of it, e.g. with ffmpeg's `amix`. Asked once to draw bird calls in, the model drew none |
| A word dropped | cut the waveform in the gaps around the word |
| A lost bit of speech restored | record it again. The model draws something that looks like speech but was never said, so in a real recording it would be a forgery |

## Steps

1. **Find it.** `look` at the whole recording, then `look --at START:END` at each place, and read that picture.
2. **Set the spans.** One `--at` for each place, all in one call when it is the same sound. Strikes whose tails run into each other are one place. Start just before the sound and end where it has faded: inside a span the model may also thin out quiet room sound that you want, outside it nothing changes. A sound that goes on for long under a voice takes one long span (at most 60 s per call); the tool splits it into several pictures.

   **Where the unwanted sound is alone for more than a few seconds**, such as applause between two sentences, use `--silence START:END` there and `--at` only for the rest. The two may touch. Nothing has to be kept there, so it needs no model and costs nothing. Above all, every picture that the model gets has to show some of the sound you want to keep: given 8 s of nothing but applause and told to keep a voice, it drew a voice, a different one each time, and what was left of the applause babbled like speech.
3. **Describe the picture, not the sound.** This decides success. "Remove the bird song" left real birdsong untouched; describing its strokes and their height took it out. In `--what`, give the shape, how thick or faint it is, between which kHz it lies (a rough reading is enough), and every part of it: the sharp vertical line where a bell is struck and the grey haze after it belong to the sound, and stay in if you leave them out. The model gets the picture without labels: it is told the scale, 0-12 kHz from bottom to top, but not the recording's seconds, so don't write "at 7.1 s". Where in the picture a short span lies, the tool tells it. In `--keep`, describe the wanted sound the same way, room sound included; the default describes a voice. Write both in English, whatever language the user speaks: everything was tested that way.

   | Sound | What it looked like in the tests |
   |---|---|
   | Voice (to keep) | stacks of lines below about 4 kHz that bend and slope; its consonants are broad, soft-edged vertical bands as high as the recording's treble reaches (the top of the picture, or about 4 kHz in old and telephone recordings) |
   | Bell | a ladder of perfectly level thin lines, always at the same heights, starting at a straight vertical edge and fading to the right over 1-2 s |
   | Chime | a staircase of short level lines, each starting at a hair-thin vertical line that runs to the top of the picture, with grey haze to the right |
   | Applause and cheering | a dense, even, fine-grained grey haze, like sandpaper, from the bottom up to where the recording's treble ends; it lies between the voice's groups of lines and also behind and between those lines. Single claps are hair-thin vertical lines, shouts and whistles faint wavy strokes |
   | Bird calls | bright arches, hooks or combs of thin slanted strokes, mostly between 2 and 9 kHz, often with a hazy tail |
   | Clock ticks | short level lines stacked like a comb, repeating at even steps |
   | Footsteps | groups of hair-thin, faint, full-height vertical lines, with grey grain between them |

   What worked for a chime that rang three times during a speech (`examples/speech_with_chime.flac` in the repository):

   ```bash
   uv run $A erase speech_with_chime.flac -o clean.wav --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
     --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
     --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
   ```

   What worked for a cheering stadium (`examples/speech_with_crowd.flac` in the repository). The crowd is under the whole passage and never alone for more than 6 s, so one span covers it all, and `--keep` says that the pauses should end up silent:

   ```bash
   uv run $A erase speech_with_crowd.flac -o clean.wav --at 0:15.2 \
     --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
     --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
   ```
4. **Erase.** The tool prints how many edits it will make, four at a time. One short place took 33 to 85 s in the tests, three places 43 to 87 s, and a 60 s span needs 18 edits. Give a long call a long timeout or run it in the background. If it breaks off, run the same command again: finished edits are kept. `--pictures DIR` keeps all pictures even after success: look there at what the model drew, and delete an edit to have only that one made again. `--hz LOW:HIGH` leaves all other pitches untouched; it is optional and must be generous, because a band drawn slightly too narrow leaves the sound in.
5. **Check the work.** Exit status 3 means that the tool's own check rejected the result: the model redrew a picture, or its two edits of one picture contradict each other. The files are there to look at, not to hand over. Run the same command once more: it keeps the good edits and makes only the doubtful ones anew. If it is rejected again, do what the REJECTED line says.

   Status 0 only means that nothing looked wrong to the tool. You can't hear the result, so read `rec_clean.check.png` (with several spans, one such file for each): the REMOVED panel should hold only the unwanted sound. Clear, bending voice stacks in it, or a soft patch right before or after a word (a consonant), mean that the edit took some of the voice; faint traces are normal. AFTER must not show lines that BEFORE doesn't have: those are the model's own. To see them better, `look` at `rec_clean.removed.wav`, which is the same thing to listen to.

   For each span the tool prints how many of the loud spots it turned down by more than 6 dB, how loud the removed sound is next to the whole, and by how much the model drew the whole picture darker or brighter (already corrected). These are for information. NOTE lines say what needs a closer look.
   - The sound is still there: describe its strokes more exactly, or name the ones that were missed.
   - The voice was eaten: describe the voice, its consonants too, in `--keep`, add `--hz`, or shorten the span.
   - Lines that were never there: give the stretches without any wanted sound to `--silence`.
   - Erase again from the original, not from the cleaned file. Only when places need different descriptions, run one after the other, each on the result before it: what you don't name stays identical. If such a place touches a silenced stretch, name that stretch with `--silence` again in the same call, or a blip of the old sound stays at the seam.
6. **Hand over** the cleaned file and the removed sound, and ask the user to listen: a good picture is not proof of a good sound. A silenced stretch is completely silent, which can sound like a hole between two stretches of room sound. Say so, and offer to cut it out or to lay some of the recording's own room sound under it, if there is any without the noise.

To put it back into a clip without touching the picture: `ffmpeg -i clip.mp4 -i rec_clean.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k clip_clean.mp4`.

## Without an API: `--by-hand`

Add `--by-hand` to the same `erase` command. It writes the pictures and the prompt to `rec_clean.pictures/`, says which file to save each edited picture as, and stops with exit status 1, because there is no result yet. Once those files are there, the same command finishes the job. Any editor will do that keeps the rest of the picture exactly in place. Nano Banana 3 does. Nano Banana 2.1 came close on the one chime it was tried on, and a GPT image model redrew the picture and damaged the voice; the tool rejects such a picture.

## Limits

- It only turns things down. Where the unwanted sound covered the voice completely, a dent stays, and a sound as loud as the voice can leave a faint haze.
- The picture ends at 12 kHz; above that the sound follows the gain found at 11-12 kHz.
- Where a crowd is as loud as the voice, about a tenth of its power stays under the words (-8 to -10 dB), and the voice loses some brightness (3 to 7 dB between 1 and 4 kHz).
- Not tested: music, several speakers, sirens, wind.
- If the recording is evidence or an archive piece, keep the original next to the cleaned one and say that a sound was removed.
