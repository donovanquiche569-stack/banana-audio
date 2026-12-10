# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · **Deutsch** · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Entfernt ein bestimmtes Geräusch aus einer Aufnahme (eine Glocke, einen Signalton, Vogelrufe, Schritte) und lässt die Stimme stehen.

Ein Spektrogramm zeigt Ton als Bild. Du beschreibst, wie das störende Geräusch in diesem Bild aussieht, Googles Bildmodell Nano Banana 3 löscht es dort, und das bearbeitete Bild dient dann als Maske für deine Originalaufnahme. Es wird kein Ton erzeugt, und das Bild wird nie in Ton zurückverwandelt: Die Aufnahme wird nur dort leiser, wo das Bild dunkel geworden ist, und alles außerhalb der angegebenen Abschnitte bleibt exakt, wie es war.

![Vorher, nachher und was entfernt wurde](../examples/check.png)

*Ein für diese Demo hineingemischter Signalton liegt über „We choose to go to the Moon“ (Kennedy, 1962). Oben: vorher. Mitte: nachher. Unten: was entfernt wurde. [Mit Ton abspielen](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4) oder [herunterladen](../examples/demo.mp4).*

Es ist ein Agent-Skill (für Claude Code und andere Agenten, die `SKILL.md` lesen) und zugleich ein einfaches Kommandozeilenwerkzeug.

## Wofür es taugt und wofür nicht

Für den Test wurde einer Stimme ein Geräusch beigemischt. Die Werte geben an, wie nah das Ergebnis an der sauberen Aufnahme liegt, in dB (SI-SDR, höher ist besser). Die gewöhnlichen Rauschfilter (`afftdn` aus ffmpeg und das Python-Paket `noisereduce`) liefen mit der Einstellung, die am besten abschnitt.

| Geräusch über der Stimme | Unbearbeitet | banana-audio | Bester gewöhnlicher Rauschfilter |
|---|---|---|---|
| Ein Signalton, dreimal (das Beispiel oben) | 7,2 | **18,3** | 7,2 |
| Eine Glocke | 3,0 | **12,6** | 3,4 |
| Eine Glocke, 6 dB lauter als die Stimme | −6,0 | **9,3** | −6,0 |
| Vogelrufe | 3,0 | **15,5** | 3,1 |
| Schritte | 3,0 | **11,5** | 7,0 |
| Eine tickende Uhr | 6,0 | **8,6** | 7,0 |
| Weißes Rauschen | 8,0 | 13,0 | **14,0** |

Pro Zeile wurde nur eine Aufnahme getestet, die Werte sind also ein grober Anhaltspunkt. Auch von Lauf zu Lauf schwanken sie ein wenig: Der Wert für den Signalton ist der Mittelwert aus vier Läufen, von 18,0 bis 19,1, und die Dateien in `examples/` stammen aus dem Lauf mit 19,1. Die übrigen Aufnahmen liegen nicht in diesem Repository.

Es ist das falsche Werkzeug für gleichmäßiges Rauschen (nimm einen Rauschfilter), für Musik oder andere Stimmen unter der Stimme (nimm ein Werkzeug zur Stem-Trennung) und zum Hinzufügen oder Wiederherstellen von Ton: Als es eine Lücke füllen sollte, zeichnete das Modell Worte, die nie gesprochen wurden. Menschenmengen, mehrere Sprecher, Sirenen und Wind sind ungetestet.

## Installation

Du brauchst [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (oder Python 3.10+ mit numpy) und einen [Gemini-API-Schlüssel](https://aistudio.google.com/apikey) mit aktivierter Abrechnung, denn Googles Bildmodelle haben kein kostenloses Kontingent. [Ohne Schlüssel](#wohin-die-bilder-gehen) kannst du die Bilder selbst bearbeiten.

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

Das ist der Skill-Ordner von Claude Code; andere Agenten haben ihren eigenen. Dann bitte einfach darum: *„Entferne den Signalton aus interview.wav.“* Der Agent sieht sich das Bild an, beschreibt das Geräusch, löscht es und prüft das Ergebnis.

## Auf der Kommandozeile

```bash
cd ~/.claude/skills/banana-audio

# 1. Wo ist das Geräusch, und wie sieht es aus?
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. Löschen: ein --at für jede Stelle
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

Du bekommst `clean.wav`, `clean.removed.wav` mit dem entfernten Geräusch und für jede Stelle ein Bild mit BEFORE (vorher), AFTER (nachher) und REMOVED (entfernt). Taucht in REMOVED die Stimme auf, hat die Bearbeitung etwas von ihr mitgenommen.

**Alles hängt an der Beschreibung.** „Entferne die Vögel“ bewirkte nichts (3,0 → 3,1 dB); erst als ihre Striche und deren Höhe beschrieben waren, verschwanden sie (→ 15,6 dB; hier lag beim Beschreiben das Bild der sauberen Aufnahme vor). In [SKILL.md](../SKILL.md) steht, wie häufige Geräusche aussehen. Schreib die Beschreibung auf Englisch: So wurde hier alles getestet.

## Wohin die Bilder gehen

| Du hast | Einstellen |
|---|---|
| Einen Gemini-API-Schlüssel | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (dessen API-Schlüssel) und `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Ein Gateway, das die Gemini-API spricht | `GEMINI_API_KEY` (dessen Schlüssel) und `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Keine API | nichts: Häng `--by-hand` an. Das Werkzeug speichert die Bilder und den Prompt und hält an. Bearbeite die Bilder in einem beliebigen Programm und ruf denselben Befehl noch einmal auf, dann geht es von dort weiter |

`GOOGLE_API_KEY` wird nur gelesen, wenn `GEMINI_API_KEY` nicht gesetzt ist.

- **Kosten:** etwa 6 US-Cent pro Bild bei Googles [Preisen](https://ai.google.dev/gemini-api/docs/pricing) vom Dezember 2026. Jedes Bild wird zweimal bearbeitet und gemittelt, eine kurze Stelle kostet also etwa 12 Cent. Bricht ein Lauf ab, bleiben die fertigen Bilder erhalten, und der nächste macht dort weiter.
- **Datenschutz:** Ein Bild zeigt 8,2 Sekunden deiner Aufnahme, und ein Spektrogramm lässt sich in verständliche Sprache zurückverwandeln. Schick nichts, was du nicht weitergeben darfst.
- **Getestet** unter Linux, über Vertex AI und über ein Gateway. Für die direkte Gemini-API war kein gültiger Schlüssel zur Hand: Googles Server akzeptiert das Format der Anfrage, der Rest dieses Wegs wurde mit einem Mock-Server getestet.
- **Andere Modelle:** Beim schwierigsten der drei Signaltöne (unbearbeitet 9,8 dB, 17 bis 19 mit Nano Banana 3) ergab ein Versuch mit Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) 15,0. Eine Bearbeitung mit einem GPT-Bildmodell ergab 4,0: Es zeichnete das Bild neu und beschädigte die Stimme. Das Werkzeug warnt, wenn das passiert.

## So funktioniert es

1. Aus jedem Abschnitt werden ein oder mehrere Graustufenbilder, die je 8,2 Sekunden und 0–12 kHz zeigen (24 kHz Abtastrate, FFT mit 1024 Punkten, 80 dB von Schwarz bis Weiß).
2. Nano Banana 3 löscht die beschriebene Form, zweimal.
3. Der Unterschied zwischen dem Bild vorher und nachher, über beide Bearbeitungen gemittelt und um Verschiebungen der Gesamthelligkeit korrigiert, gibt an, um wie viele dB jeder Punkt leiser wird. Diese Absenkung wird bei voller Abtastrate auf jeden Kanal des Originals angewendet, dessen eigene Phase dabei erhalten bleibt. Oberhalb von 12 kHz folgt sie dem Wert bei 11–12 kHz.

Lange Aufnahmen sind kein Problem: An das Modell gehen nur die 8,2-Sekunden-Bilder rund um deine Abschnitte. Die Verarbeitung einer Stunde Stereo dauerte, abgesehen von der Zeit des Modells, weniger als eine Minute und belegte 3,5 GB Speicher.

Man kann auch das bearbeitete Bild selbst wieder in Ton verwandeln, aber dann ist die ganze Aufnahme künstlich.

`uv run tests/test_offline.py` prüft das alles, ohne ein Modell aufzurufen.

## Dank

- Die Idee stammt von [rikard_io](https://x.com/rikard_io/status/2130413584966365362): „Kann man mit Nano Banana 3 Audio bearbeiten? Ja! Sollte man? Wahrscheinlich nicht.“
- Die Rede ist [gemeinfrei](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) (John F. Kennedy Presidential Library). Der Signalton ist [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) von Qvantor, CC0; er wurde für dieses Beispiel hineingemischt.
- Nicht mit Google verbunden. [MIT-Lizenz](../LICENSE).
