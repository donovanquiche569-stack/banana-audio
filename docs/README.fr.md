# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · **Français** · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Effacez un son précis d'un enregistrement (une cloche, un carillon, des chants d'oiseaux, des pas) et gardez la voix.

Un spectrogramme montre le son sous forme d'image. Vous décrivez à quoi ressemble le son indésirable dans cette image ; le modèle d'image de Google, Nano Banana 3, l'y efface, puis l'image modifiée sert de masque sur l'enregistrement d'origine. Aucun son n'est généré et l'image n'est jamais reconvertie en audio : l'enregistrement est seulement atténué là où l'image s'est assombrie, et tout ce qui se trouve hors des passages indiqués reste exactement tel quel.

![Avant, après et ce qui a été retiré](../examples/check.png)

*Un carillon, ajouté pour cette démonstration, sonne sur « We choose to go to the Moon » (Kennedy, 1962). En haut : avant. Au milieu : après. En bas : ce qui a été retiré. [Écouter](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4) ou [télécharger](../examples/demo.mp4).*

C'est à la fois une skill pour agents (Claude Code et les autres agents qui lisent `SKILL.md`) et un simple outil en ligne de commande.

## Ce qu'il fait bien et ce qu'il ne fait pas

Les scores indiquent à quel point le résultat est proche de l'enregistrement propre, en dB (SI-SDR, plus c'est haut, mieux c'est), pour une voix à laquelle un son a été mélangé. Les réducteurs de bruit classiques (`afftdn` de ffmpeg et le paquet Python `noisereduce`) ont été utilisés avec le réglage qui donnait le meilleur score.

| Son par-dessus la voix | Sans traitement | banana-audio | Meilleur réducteur de bruit classique |
|---|---|---|---|
| Un carillon, trois fois (l'exemple ci-dessus) | 7,2 | **18,3** | 7,2 |
| Une cloche | 3,0 | **12,6** | 3,4 |
| Une cloche 6 dB plus forte que la voix | −6,0 | **9,3** | −6,0 |
| Chants d'oiseaux | 3,0 | **15,5** | 3,1 |
| Bruits de pas | 3,0 | **11,5** | 7,0 |
| Tic-tac d'une horloge | 6,0 | **8,6** | 7,0 |
| Bruit blanc | 8,0 | 13,0 | **14,0** |

Il n'y a qu'un enregistrement par ligne : prenez ces chiffres comme un ordre de grandeur. Les résultats varient aussi un peu d'une exécution à l'autre : le score du carillon est la moyenne de quatre exécutions, de 18,0 à 19,1, et les fichiers de `examples/` viennent de l'exécution à 19,1. Les autres enregistrements ne sont pas dans ce dépôt.

Ce n'est pas le bon outil pour un souffle régulier (prenez un réducteur de bruit), pour de la musique ou d'autres voix en arrière-plan (prenez un outil de séparation de sources), ni pour ajouter ou restaurer un son : quand on lui a demandé de combler un trou, le modèle a dessiné des paroles que personne n'avait prononcées. Foules, locuteurs multiples, sirènes et vent n'ont pas été testés.

## Installation

Il vous faut [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (ou Python 3.10+ avec numpy) et une [clé d'API Gemini](https://aistudio.google.com/apikey) avec facturation activée, car les modèles d'image de Google n'ont pas d'offre gratuite. [Sans clé](#où-vont-les-images), vous pouvez modifier les images vous-même.

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

C'est le dossier de skills de Claude Code ; les autres agents ont le leur. Demandez ensuite : *« Enlève le carillon du fichier interview.wav. »* L'agent regarde l'image, décrit le son, l'efface et vérifie le résultat.

## En ligne de commande

```bash
cd ~/.claude/skills/banana-audio

# 1. Où est le son, et à quoi ressemble-t-il ?
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. L'effacer : un --at par passage
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

Vous obtenez `clean.wav`, `clean.removed.wav` avec le son retiré, et une image par passage avec BEFORE (avant), AFTER (après) et REMOVED (ce qui a été retiré). Si la voix apparaît dans REMOVED, la retouche en a emporté une partie.

**Tout dépend de la description.** « Enlève les oiseaux » n'a rien changé (3,0 → 3,1 dB) ; décrire leurs traits et leur hauteur les a fait disparaître (→ 15,6 dB ; dans ce cas, on avait l'image de l'enregistrement propre sous les yeux pour rédiger la description). [SKILL.md](../SKILL.md) indique à quoi ressemblent les sons courants. Écrivez la description en anglais : ici, tout a été testé ainsi.

## Où vont les images

| Vous avez | Définissez |
|---|---|
| Une clé d'API Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (sa clé d'API) et `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Une passerelle compatible avec l'API Gemini | `GEMINI_API_KEY` (sa clé) et `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Aucune API | rien : ajoutez `--by-hand`. L'outil enregistre les images et le prompt, puis s'arrête. Modifiez les images dans l'application de votre choix, relancez la même commande, et elle reprend à partir de là |

`GOOGLE_API_KEY` n'est lue que si `GEMINI_API_KEY` n'est pas définie.

- **Coût :** environ 6 cents américains par image aux [tarifs](https://ai.google.dev/gemini-api/docs/pricing) de Google de décembre 2026. Chaque image est modifiée deux fois et la moyenne est retenue, soit environ 12 cents pour un court passage. Si une exécution s'interrompt, les images terminées sont conservées et la suivante repart de là.
- **Confidentialité :** une image montre 8,2 secondes de votre enregistrement, et un spectrogramme peut être reconverti en parole compréhensible. N'envoyez pas ce que vous ne pouvez pas partager.
- **Testé** sous Linux, via Vertex AI et via une passerelle. Pour l'API Gemini directe, aucune clé valide n'était disponible : le serveur de Google accepte le format de la requête, et le reste de ce chemin a été testé avec un serveur factice.
- **Autres modèles :** sur le plus difficile des trois carillons (9,8 dB sans traitement, 17 à 19 avec Nano Banana 3), un essai avec Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) a donné 15,0. Une retouche faite avec un modèle d'image GPT a donné 4,0 : il a redessiné l'image et abîmé la voix. L'outil avertit quand cela arrive.

## Comment ça marche

1. Chaque passage devient une ou plusieurs images en niveaux de gris de 8,2 secondes et 0-12 kHz (son à 24 kHz, FFT de 1024 points, 80 dB du noir au blanc).
2. Nano Banana 3 efface la forme décrite, deux fois.
3. La différence entre l'image d'avant et celle d'après, moyennée sur les deux retouches et corrigée des écarts de luminosité globale, donne le nombre de dB dont chaque point est atténué. Ce gain est appliqué à l'original à sa fréquence d'échantillonnage d'origine, sur tous les canaux, en conservant la phase de chacun. Au-dessus de 12 kHz, il suit le gain trouvé à 11-12 kHz.

Les longs enregistrements ne posent pas de problème : seules les images de 8,2 secondes autour de vos passages partent vers le modèle. Traiter une heure de stéréo a pris moins d'une minute, hors temps du modèle, et a utilisé 3,5 Go de mémoire.

On peut aussi reconvertir l'image modifiée elle-même en son, mais alors tout l'enregistrement devient artificiel.

`uv run tests/test_offline.py` vérifie tout cela sans appeler de modèle.

## Crédits

- L'idée vient de [rikard_io](https://x.com/rikard_io/status/2130413584966365362) : « Peut-on utiliser Nano Banana 3 pour modifier de l'audio ? Oui ! Faut-il le faire ? Probablement pas. »
- Le discours est dans le [domaine public](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) (bibliothèque présidentielle John F. Kennedy). Le carillon est [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) de Qvantor, CC0 ; il a été ajouté pour cet exemple.
- Projet non affilié à Google. [Licence MIT](../LICENSE).
