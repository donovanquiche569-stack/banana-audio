# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · **Français** · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Effacez un son précis d'un enregistrement (les applaudissements et acclamations d'une foule, un carillon, des chants d'oiseaux, des pas) et gardez tout le reste.

Un spectrogramme montre le son sous forme d'image. Vous décrivez à quoi ressemble le son indésirable dans cette image ; le modèle d'image de Google, Nano Banana 3, l'y efface, puis l'image modifiée sert de masque sur l'enregistrement d'origine. Aucun son n'est généré et l'image n'est jamais reconvertie en audio : l'enregistrement est seulement atténué là où l'image s'est assombrie, et tout ce qui se trouve hors des passages indiqués reste exactement tel quel.

![Avant, après et ce qui a été retiré](../examples/check.png)

*Les applaudissements et acclamations pendant « We choose to go to the Moon » (Kennedy, 1962). Ils sont dans l'enregistrement d'origine ; rien n'a été ajouté. En haut : l'enregistrement d'origine. Au milieu : après. En bas : ce qui a été retiré. [Écouter](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) ou [télécharger](../examples/demo.mp4).*

C'est à la fois une skill pour agents (Claude Code, Codex, Antigravity et les autres agents qui lisent `SKILL.md`) et un simple outil en ligne de commande.

## Ce qu'il fait bien et ce qu'il ne fait pas

Il sert à retirer **un seul** son en gardant les autres. Là où ce son recouvre la voix, [la voix y perd aussi](#ce-que-perd-la-voix). Si seule la voix doit rester, prenez plutôt un débruiteur vocal par IA comme [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) : il est gratuit, tourne sur votre propre machine et retire tout sauf la voix.

Les scores indiquent à quel point le résultat est proche de l'enregistrement propre, en dB (SI-SDR, plus c'est haut, mieux c'est), pour une voix à laquelle un son a été mélangé. Les réducteurs de bruit classiques (`afftdn` de ffmpeg et le paquet Python `noisereduce`) ont été utilisés avec le réglage qui donnait le meilleur score, DeepFilterNet 3 avec ses réglages par défaut.

| Enregistrement | Son par-dessus la voix | Sans traitement | banana-audio | Meilleur réducteur de bruit classique | DeepFilterNet 3 |
|---|---|---|---|---|---|
| Stade | Applaudissements et acclamations, aussi forts que la voix | 1,4 | **7,0** | 4,7 | 5,5 |
| Stade | Un carillon, trois fois | 7,2 | **18,3** | 7,2 | 10,8 |
| Narration | Une cloche | 3,0 | 12,6 | 3,4 | **13,7** |
| Narration | Une cloche 6 dB plus forte que la voix | −6,0 | 9,3 | −6,0 | **11,7** |
| Narration | Chants d'oiseaux | 3,0 | 15,5 | 3,1 | **17,3** |
| Narration | Bruits de pas | 3,0 | 11,5 | 7,0 | **17,4** |
| Narration | Tic-tac d'une horloge | 6,0 | 8,6 | 7,0 | **11,6** |
| Narration | Bruit blanc | 8,0 | 13,0 | 14,0 | **14,5** |

L'enregistrement du stade (le discours de Kennedy) a un son d'ambiance qui doit rester. DeepFilterNet le retire aussi : entre les mots, il passe de −37 à −88 dB, alors que banana-audio le laisse tel quel. La narration n'a rien derrière la voix, et là, DeepFilterNet est toujours devant.

Pour la foule, du bruit pris à d'autres moments du discours a été superposé à trois passages qui n'en avaient pas, et chacun a été nettoyé trois fois ; le score est la moyenne. Les autres lignes reposent sur un seul enregistrement chacune : prenez-les à titre indicatif. Les résultats varient aussi d'une exécution à l'autre, parfois beaucoup : le score du carillon est la moyenne de quatre exécutions, de 18,0 à 19,1 ; la cloche la plus forte a obtenu 9,3 à la première exécution, celle du tableau, et 4,1 à la seconde. Les fichiers du carillon sont dans [`examples/`](../examples) ; la narration n'est pas dans ce dépôt.

Ce n'est pas non plus le bon outil pour retirer de la musique ou d'autres voix en arrière-plan (prenez un outil de séparation de sources), ni pour ajouter ou restaurer un son : quand on lui a demandé de combler un trou, le modèle a dessiné des paroles que personne n'avait prononcées. Locuteurs multiples, sirènes et vent n'ont pas été testés.

### Ce que perd la voix

Là où le son indésirable recouvre la voix, l'atténuer emporte aussi une partie de la voix. Dans les tests, la voix a perdu cette part de son énergie (3 dB, c'est la moitié) :

| Son par-dessus la voix | 1-4 kHz | 4-12 kHz (aigus) |
|---|---|---|
| Chants d'oiseaux, bruits de pas, tic-tac d'une horloge | 0,4 à 1,5 dB | 0,3 à 2,2 dB |
| Un carillon | 0,3 à 0,6 dB | 1,5 à 1,6 dB \* |
| Une cloche | 1,9 dB | 0,6 dB |
| Une cloche 6 dB plus forte que la voix | 3,5 dB | 3,2 à 6,3 dB |
| Applaudissements et acclamations, aussi forts que la voix | 5,0 dB en moyenne (3,4 à 6,8) | 2,5 dB en moyenne (0,5 à 4,7) \* |
| Bruit blanc | 2,9 dB | 11,1 dB |

\* Seulement jusqu'à 5 kHz, où s'arrête la voix dans l'enregistrement du stade. L'effet des applaudissements sur les aigus d'un enregistrement moderne n'a pas été testé.

Plus le son indésirable est fort et plus il remplit l'image, plus la voix y perd. En dessous de 1 kHz, la perte n'a pas dépassé 2 dB. Ce sont des moyennes sur tout le passage traité : certaines consonnes peuvent perdre beaucoup plus. Ces valeurs ont été calculées en atténuant de la même façon l'enregistrement propre de la voix ; personne ne les a jugées à l'oreille.

Sur la narration, DeepFilterNet 3 a mieux préservé les aigus : 0,6 dB de perte avec la cloche la plus forte, 3,4 dB avec le bruit blanc. Si préserver les aigus compte plus pour vous qu'éliminer jusqu'au dernier reste de bruit, ajoutez `--hz LOW:HIGH` : l'outil ne touche alors pas aux autres fréquences, et ce qui s'y trouve du son indésirable reste aussi.

## Installation

Il vous faut [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (ou Python 3.10+ avec numpy) et une [clé d'API Gemini](https://aistudio.google.com/apikey) avec facturation activée, car les modèles d'image de Google n'ont pas d'offre gratuite. [Sans clé](#où-vont-les-images), vous pouvez modifier les images vous-même.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

L'installateur (il lui faut Node.js) demande à quel agent la skill est destinée. Elle s'installe aussi comme plugin, également en une ligne :

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

Demandez ensuite : *« Enlève les applaudissements du fichier speech.wav. »* L'agent regarde l'image, décrit le son, l'efface et vérifie le résultat.

## En ligne de commande

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. Où est le son, et à quoi ressemble-t-il ?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. L'effacer : un --at par passage
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

Vous obtenez `clean.wav`, `clean.removed.wav` avec le son retiré, et une image par passage avec BEFORE (avant), AFTER (après) et REMOVED (ce qui a été retiré). Si la voix apparaît dans REMOVED, la retouche en a emporté une partie.

L'outil se contrôle aussi lui-même. Si le modèle a redessiné une image, ou si ses deux retouches d'une même image se contredisent, il rejette le résultat et se termine avec le code de sortie 3. Relancez la même commande : seules les retouches douteuses sont refaites.

Là où le son indésirable est seul, par exemple de longs applaudissements entre deux phrases, écrivez `--silence START:END` au lieu de `--at`. Ce passage devient silencieux sans passer par le modèle : cela ne coûte rien, et le modèle ne peut pas y dessiner une voix qui n'a jamais existé.

**Tout dépend de la description.** « Enlève les oiseaux » n'a rien changé (3,0 → 3,1 dB) ; décrire leurs traits et leur hauteur les a fait disparaître (→ 15,6 dB ; dans ce cas, on avait l'image de l'enregistrement propre sous les yeux pour rédiger la description). [SKILL.md](../skills/banana-audio/SKILL.md) indique à quoi ressemblent les sons courants. Écrivez la description en anglais : ici, tout a été testé ainsi.

## Où vont les images

| Vous avez | Définissez |
|---|---|
| Une clé d'API Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (sa clé d'API) et `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Une passerelle compatible avec l'API Gemini | `GEMINI_API_KEY` (sa clé) et `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Aucune API | rien : ajoutez `--by-hand`. L'outil enregistre les images et le prompt, puis s'arrête. Modifiez les images dans l'application de votre choix, relancez la même commande, et elle reprend à partir de là |

`GOOGLE_API_KEY` n'est lue que si `GEMINI_API_KEY` n'est pas définie.

- **Coût :** environ 6 cents américains par image aux [tarifs](https://ai.google.dev/gemini-api/docs/pricing) de Google de décembre 2026. Chaque image est modifiée deux fois et la moyenne est retenue, soit environ 12 cents pour un court passage et 24 pour l'exemple ci-dessus. Si une exécution s'interrompt, les images terminées sont conservées et la suivante repart de là.
- **Confidentialité :** une image montre 8,2 secondes de votre enregistrement, et un spectrogramme peut être reconverti en parole compréhensible. N'envoyez pas ce que vous ne pouvez pas partager.
- **Testé** sous Linux, via Vertex AI et via une passerelle. Pour l'API Gemini directe, aucune clé valide n'était disponible : le serveur de Google accepte le format de la requête, et le reste de ce chemin a été testé avec un serveur factice.
- **Autres modèles :** sur le plus difficile des trois carillons (9,8 dB sans traitement, 17 à 19 avec Nano Banana 3), un essai avec Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) a donné 15,0. Une retouche faite avec un modèle d'image GPT a donné 4,0 : il a redessiné l'image et abîmé la voix. L'outil rejette une telle image.

## Comment ça marche

1. Chaque passage devient une ou plusieurs images en niveaux de gris de 8,2 secondes et 0-12 kHz (son à 24 kHz, FFT de 1024 points, 80 dB du noir au blanc).
2. Nano Banana 3 efface la forme décrite, deux fois.
3. La différence entre l'image d'avant et celle d'après, moyennée sur les deux retouches et corrigée des écarts de luminosité globale, donne le nombre de dB dont chaque point est atténué. Ce gain est appliqué à l'original à sa fréquence d'échantillonnage d'origine, sur tous les canaux, en conservant la phase de chacun. Au-dessus de 12 kHz, il suit le gain trouvé à 11-12 kHz.

Les longs enregistrements ne posent pas de problème : seules les images de 8,2 secondes autour de vos passages partent vers le modèle. Traiter une heure de stéréo a pris moins d'une minute, hors temps du modèle, et a utilisé 3,5 Go de mémoire.

On peut aussi reconvertir l'image modifiée elle-même en son, mais alors tout l'enregistrement devient artificiel.

`uv run tests/test_offline.py` vérifie tout cela sans appeler de modèle.

## Crédits

- L'idée vient de [rikard_io](https://x.com/rikard_io/status/2130413584966365362) : « Peut-on utiliser Nano Banana 3 pour modifier de l'audio ? Oui ! Faut-il le faire ? Probablement pas. »
- Le discours est dans le domaine public : le [son](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) vient de la bibliothèque présidentielle John F. Kennedy, et le [film](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv) utilisé dans la démonstration, de la NASA. Le carillon est [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/) de Qvantor, CC0 ; il a été ajouté pour le second exemple. La banane de la démonstration vient de [Noto Emoji](https://github.com/googlefonts/noto-emoji), de Google.
- Projet non affilié à Google. [Licence MIT](../LICENSE).
