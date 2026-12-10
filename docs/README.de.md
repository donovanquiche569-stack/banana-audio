# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · **Deutsch** · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Entfernt ein bestimmtes Geräusch aus einer Aufnahme (Applaus und Jubel, einen Signalton, Vogelrufe, Schritte) und lässt alles andere stehen.

Ein Spektrogramm zeigt Ton als Bild. Du beschreibst, wie das störende Geräusch in diesem Bild aussieht, Googles Bildmodell Nano Banana 3 löscht es dort, und das bearbeitete Bild dient dann als Maske für deine Originalaufnahme. Es wird kein Ton erzeugt, und das Bild wird nie in Ton zurückverwandelt: Die Aufnahme wird nur dort leiser, wo das Bild dunkel geworden ist, und alles außerhalb der angegebenen Abschnitte bleibt exakt, wie es war.

![Vorher, nachher und was entfernt wurde](../examples/check.png)

*Applaus und Jubel bei „We choose to go to the Moon“ (Kennedy, 1962). Beides gehört zur Originalaufnahme, nichts wurde hineingemischt. Oben: die Originalaufnahme. Mitte: nachher. Unten: was entfernt wurde. [Mit Ton abspielen](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) oder [herunterladen](../examples/demo.mp4).*

Es ist ein Agent-Skill (für Claude Code, Codex, Antigravity und andere Agenten, die `SKILL.md` lesen) und zugleich ein einfaches Kommandozeilenwerkzeug.

## Wofür es taugt und wofür nicht

Es taugt dafür, **ein** Geräusch zu entfernen und alles andere stehen zu lassen. Wo das störende Geräusch über der Stimme liegt, [verliert auch die Stimme etwas](#was-die-stimme-verliert). Soll nur die Stimme übrig bleiben, nimm einen KI-Rauschfilter für Sprache wie [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet): Er ist kostenlos, läuft auf dem eigenen Rechner und entfernt alles außer der Stimme.

Für den Test wurde einer Stimme ein Geräusch beigemischt. Die Werte geben an, wie nah das Ergebnis an der sauberen Aufnahme liegt, in dB (SI-SDR, höher ist besser). Die klassischen Rauschfilter (`afftdn` aus ffmpeg und das Python-Paket `noisereduce`) liefen mit der Einstellung, die am besten abschnitt, DeepFilterNet 3 mit den Standardeinstellungen.

| Aufnahme | Geräusch über der Stimme | Unbearbeitet | banana-audio | Bester klassischer Rauschfilter | DeepFilterNet 3 |
|---|---|---|---|---|---|
| Stadion | Applaus und Jubel, so laut wie die Stimme | 1,4 | **7,0** | 4,7 | 5,5 |
| Stadion | Ein Signalton, dreimal | 7,2 | **18,3** | 7,2 | 10,8 |
| Sprecher | Eine Glocke | 3,0 | 12,6 | 3,4 | **13,7** |
| Sprecher | Eine Glocke, 6 dB lauter als die Stimme | −6,0 | 9,3 | −6,0 | **11,7** |
| Sprecher | Vogelrufe | 3,0 | 15,5 | 3,1 | **17,3** |
| Sprecher | Schritte | 3,0 | 11,5 | 7,0 | **17,4** |
| Sprecher | Eine tickende Uhr | 6,0 | 8,6 | 7,0 | **11,6** |
| Sprecher | Weißes Rauschen | 8,0 | 13,0 | 14,0 | **14,5** |

Die Stadionaufnahme (Kennedys Rede) hat einen Hintergrund, der bleiben soll. DeepFilterNet entfernt ihn mit: Zwischen den Wörtern fällt er von −37 auf −88 dB, während banana-audio ihn lässt, wie er ist. Bei der Sprecheraufnahme ist hinter der Stimme nichts, und dort liegt DeepFilterNet jedes Mal vorn.

Für Applaus und Jubel wurde Publikumslärm von anderen Stellen der Rede über drei Abschnitte gelegt, in denen keiner zu hören ist, und jeder Abschnitt dreimal bereinigt; der Wert ist das Mittel. In den übrigen Zeilen wurde jeweils nur eine Aufnahme getestet, die Werte sind also ein grober Anhaltspunkt. Auch von Lauf zu Lauf schwanken sie, manchmal stark: Der Wert für den Signalton ist der Mittelwert aus vier Läufen, von 18,0 bis 19,1; die lautere Glocke kam im ersten Lauf auf 9,3 (der Wert in der Tabelle), im zweiten auf 4,1. Die Dateien zum Signalton liegen in [`examples/`](../examples), die Sprecheraufnahmen sind nicht in diesem Repository.

Es ist auch das falsche Werkzeug, um Musik oder andere Stimmen unter der Stimme zu entfernen (nimm ein Werkzeug zur Stem-Trennung) oder um Ton hinzuzufügen oder wiederherzustellen: Als es eine Lücke füllen sollte, zeichnete das Modell Worte, die nie gesprochen wurden. Mehrere Sprecher, Sirenen und Wind sind ungetestet.

### Was die Stimme verliert

Wo das störende Geräusch über der Stimme liegt, geht beim Absenken auch ein Teil der Stimme verloren. In den Tests fehlte danach so viel von der Energie der Stimme (3 dB sind die Hälfte):

| Geräusch über der Stimme | 1–4 kHz | 4–12 kHz (Höhen) |
|---|---|---|
| Vogelrufe, Schritte, eine tickende Uhr | 0,4 bis 1,5 dB | 0,3 bis 2,2 dB |
| Ein Signalton | 0,3 bis 0,6 dB | 1,5 bis 1,6 dB \* |
| Eine Glocke | 1,9 dB | 0,6 dB |
| Eine Glocke, 6 dB lauter als die Stimme | 3,5 dB | 3,2 bis 6,3 dB |
| Applaus und Jubel, so laut wie die Stimme | im Mittel 5,0 dB (3,4 bis 6,8) | im Mittel 2,5 dB (0,5 bis 4,7) \* |
| Weißes Rauschen | 2,9 dB | 11,1 dB |

\* Nur bis 5 kHz, dort endet die Stimme in der Stadionaufnahme. Was Applaus mit den Höhen einer modernen Aufnahme macht, ist ungetestet.

Je lauter das störende Geräusch ist und je mehr vom Bild es füllt, desto mehr verliert die Stimme. Unter 1 kHz waren es höchstens 2 dB. Das sind Mittelwerte über den ganzen bearbeiteten Abschnitt, einzelne Konsonanten können viel mehr verlieren. Die Werte wurden berechnet, indem die saubere Aufnahme der Stimme genauso abgesenkt wurde; nach Gehör hat sie niemand beurteilt.

Die Höhen der Sprecheraufnahme schonte DeepFilterNet 3 mehr: 0,6 dB Verlust bei der lauteren Glocke, 3,4 dB bei weißem Rauschen. Wenn dir die Höhen wichtiger sind als der letzte Rest des Geräuschs, nimm `--hz LOW:HIGH` dazu: Das Werkzeug lässt dann alle anderen Frequenzen in Ruhe, und was dort vom störenden Geräusch liegt, bleibt ebenfalls stehen.

## Installation

Du brauchst [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (oder Python 3.10+ mit numpy) und einen [Gemini-API-Schlüssel](https://aistudio.google.com/apikey) mit aktivierter Abrechnung, denn Googles Bildmodelle haben kein kostenloses Kontingent. [Ohne Schlüssel](#wohin-die-bilder-gehen) kannst du die Bilder selbst bearbeiten.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

Das Installationsprogramm (es braucht Node.js) fragt, für welchen Agenten der Skill ist. Ebenfalls mit einer Zeile lässt er sich als Plugin installieren:

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

Dann sag einfach: *„Entferne den Applaus aus speech.wav.“* Der Agent sieht sich das Bild an, beschreibt das Geräusch, löscht es und prüft das Ergebnis.

## Auf der Kommandozeile

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. Wo ist das Geräusch, und wie sieht es aus?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. Löschen: ein --at für jede Stelle
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

Du bekommst `clean.wav`, `clean.removed.wav` mit dem entfernten Geräusch und für jede Stelle ein Bild mit BEFORE (vorher), AFTER (nachher) und REMOVED (entfernt). Taucht in REMOVED die Stimme auf, hat die Bearbeitung etwas von ihr mitgenommen.

Das Werkzeug prüft sich auch selbst. Hat das Modell ein Bild neu gezeichnet oder widersprechen sich die zwei Bearbeitungen desselben Bildes, verwirft es das Ergebnis und endet mit dem Exit-Status 3. Führ denselben Befehl noch einmal aus: Nur die zweifelhaften Bearbeitungen werden neu gemacht.

Wo das störende Geräusch allein zu hören ist, etwa bei langem Applaus zwischen zwei Sätzen, schreib `--silence START:END` statt `--at`. Dieser Abschnitt wird ohne das Modell stumm geschaltet: Das kostet nichts, und das Modell kann dort keine Stimme hineinzeichnen, die es nie gab.

**Alles hängt an der Beschreibung.** „Entferne die Vögel“ bewirkte nichts (3,0 → 3,1 dB); erst als ihre Striche und deren Höhe beschrieben waren, verschwanden sie (→ 15,6 dB; hier lag beim Beschreiben das Bild der sauberen Aufnahme vor). In [SKILL.md](../skills/banana-audio/SKILL.md) steht, wie häufige Geräusche aussehen. Schreib die Beschreibung auf Englisch: So wurde hier alles getestet.

## Wohin die Bilder gehen

| Du hast | Einstellen |
|---|---|
| Einen Gemini-API-Schlüssel | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (dessen API-Schlüssel) und `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Ein Gateway, das die Gemini-API spricht | `GEMINI_API_KEY` (dessen Schlüssel) und `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Keine API | nichts: Häng `--by-hand` an. Das Werkzeug speichert die Bilder und den Prompt und hält an. Bearbeite die Bilder in einem beliebigen Programm und ruf denselben Befehl noch einmal auf, dann geht es von dort weiter |

`GOOGLE_API_KEY` wird nur gelesen, wenn `GEMINI_API_KEY` nicht gesetzt ist.

- **Kosten:** etwa 6 US-Cent pro Bild bei Googles [Preisen](https://ai.google.dev/gemini-api/docs/pricing) vom Dezember 2026. Jedes Bild wird zweimal bearbeitet und gemittelt, eine kurze Stelle kostet also etwa 12 Cent, das Beispiel oben 24. Bricht ein Lauf ab, bleiben die fertigen Bilder erhalten, und der nächste macht dort weiter.
- **Datenschutz:** Ein Bild zeigt 8,2 Sekunden deiner Aufnahme, und ein Spektrogramm lässt sich in verständliche Sprache zurückverwandeln. Schick nichts, was du nicht weitergeben darfst.
- **Getestet** unter Linux, über Vertex AI und über ein Gateway. Für die direkte Gemini-API war kein gültiger Schlüssel zur Hand: Googles Server akzeptiert das Format der Anfrage, der Rest dieses Wegs wurde mit einem Mock-Server getestet.
- **Andere Modelle:** Beim schwierigsten der drei Signaltöne (unbearbeitet 9,8 dB, 17 bis 19 mit Nano Banana 3) ergab ein Versuch mit Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) 15,0. Eine Bearbeitung mit einem GPT-Bildmodell ergab 4,0: Es zeichnete das Bild neu und beschädigte die Stimme. Ein solches Bild verwirft das Werkzeug.

## So funktioniert es

1. Aus jedem Abschnitt werden ein oder mehrere Graustufenbilder, die je 8,2 Sekunden und 0–12 kHz zeigen (24 kHz Abtastrate, FFT mit 1024 Punkten, 80 dB von Schwarz bis Weiß).
2. Nano Banana 3 löscht die beschriebene Form, zweimal.
3. Der Unterschied zwischen dem Bild vorher und nachher, über beide Bearbeitungen gemittelt und um Verschiebungen der Gesamthelligkeit korrigiert, gibt an, um wie viele dB jeder Punkt leiser wird. Diese Absenkung wird bei voller Abtastrate auf jeden Kanal des Originals angewendet, dessen eigene Phase dabei erhalten bleibt. Oberhalb von 12 kHz folgt sie dem Wert bei 11–12 kHz.

Lange Aufnahmen sind kein Problem: An das Modell gehen nur die 8,2-Sekunden-Bilder rund um deine Abschnitte. Die Verarbeitung einer Stunde Stereo dauerte, abgesehen von der Zeit des Modells, weniger als eine Minute und belegte 3,5 GB Speicher.

Man kann auch das bearbeitete Bild selbst wieder in Ton verwandeln, aber dann ist die ganze Aufnahme künstlich.

`uv run tests/test_offline.py` prüft das alles, ohne ein Modell aufzurufen.

## Dank

- Die Idee stammt von [rikard_io](https://x.com/rikard_io/status/2130413584966365362): „Kann man mit Nano Banana 3 Audio bearbeiten? Ja! Sollte man? Wahrscheinlich nicht.“
- Die Rede ist gemeinfrei: Der [Ton](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) stammt aus der John F. Kennedy Presidential Library, der [Film](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv) in der Demo von der NASA. Der Signalton ist [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) von Qvantor, CC0; er wurde für das zweite Beispiel hineingemischt. Die Banane in der Demo stammt aus Googles [Noto Emoji](https://github.com/googlefonts/noto-emoji).
- Nicht mit Google verbunden. [MIT-Lizenz](../LICENSE).
