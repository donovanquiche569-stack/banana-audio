# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español** · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Borra un sonido concreto de una grabación (los aplausos y vítores del público, un tintineo, el canto de los pájaros, unos pasos) y conserva todo lo demás.

Un espectrograma muestra el sonido como una imagen. Tú describes qué aspecto tiene en esa imagen el sonido que sobra; Nano Banana 3, el modelo de imagen de Google, lo borra ahí, y la imagen editada se usa como máscara sobre la grabación original. No se genera ningún sonido y la imagen nunca se convierte de nuevo en audio: la grabación solo se atenúa donde la imagen se oscureció, y todo lo que queda fuera de los tramos que indiques sigue exactamente igual.

![Antes, después y lo que se ha quitado](../examples/check.png)

*Los aplausos y vítores de «We choose to go to the Moon» (Kennedy, 1962). Están en la grabación original; no se ha añadido nada. Arriba: la grabación original. En medio: después. Abajo: lo que se ha quitado. [Reproducir con sonido](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) o [descargar](../examples/demo.mp4).*

Es una skill para agentes (Claude Code, Codex, Antigravity y otros agentes que leen `SKILL.md`) y también una herramienta de línea de comandos.

## Para qué sirve y para qué no

Sirve para quitar **un solo** sonido y conservar los demás. Donde ese sonido se superpone a la voz, [la voz también pierde algo](#cuánto-pierde-la-voz). Si solo quieres que quede la voz, usa un reductor de ruido para voz basado en IA, como [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet): es gratuito, funciona en tu propio ordenador y quita todo menos la voz.

La puntuación indica cuánto se acerca el resultado a la grabación limpia, en dB (SI-SDR, cuanto más alto, mejor), para una voz a la que se le mezcló un sonido. Los reductores de ruido clásicos (`afftdn` de ffmpeg y el paquete de Python `noisereduce`) se usaron con el ajuste que mejor puntuación dio; DeepFilterNet 3, con su configuración por defecto.

| Grabación | Sonido sobre la voz | Sin tratar | banana-audio | Mejor reductor de ruido clásico | DeepFilterNet 3 |
|---|---|---|---|---|---|
| Estadio | Aplausos y vítores, tan fuertes como la voz | 1,4 | **7,0** | 4,7 | 5,5 |
| Estadio | Un tintineo, tres veces | 7,2 | **18,3** | 7,2 | 10,8 |
| Narración | Una campana | 3,0 | 12,6 | 3,4 | **13,7** |
| Narración | Una campana 6 dB más fuerte que la voz | −6,0 | 9,3 | −6,0 | **11,7** |
| Narración | Canto de pájaros | 3,0 | 15,5 | 3,1 | **17,3** |
| Narración | Pasos | 3,0 | 11,5 | 7,0 | **17,4** |
| Narración | El tictac de un reloj | 6,0 | 8,6 | 7,0 | **11,6** |
| Narración | Ruido blanco | 8,0 | 13,0 | 14,0 | **14,5** |

La grabación del estadio (el discurso de Kennedy) tiene un sonido de ambiente que debe conservarse. DeepFilterNet también lo quita: entre las palabras baja de −37 a −88 dB, mientras que banana-audio lo deja como está. La narración no tiene nada detrás de la voz, y ahí DeepFilterNet gana siempre.

En la fila de los aplausos, el ruido del público de otros momentos del discurso se superpuso a tres fragmentos sin él, y cada uno se limpió tres veces; la puntuación es la media. Las demás filas son de una sola grabación cada una, así que tómalas como orientación. Los resultados también varían de una ejecución a otra, a veces mucho: la puntuación del tintineo es la media de cuatro ejecuciones, de 18,0 a 19,1; la campana más fuerte obtuvo 9,3 en la primera ejecución, que es la que figura en la tabla, y 4,1 en la segunda. Los archivos del tintineo están en [`examples/`](../examples); la narración no está en este repositorio.

Tampoco es la herramienta adecuada para quitar música o voces de otras personas por debajo de la voz (usa un separador de stems) ni para añadir o restaurar sonido: cuando se le pidió rellenar un hueco, el modelo dibujó palabras que nadie había dicho. No se ha probado con varios hablantes, sirenas ni viento.

### Cuánto pierde la voz

Donde el sonido que sobra se superpone a la voz, al atenuarlo se pierde también parte de la voz. En las pruebas, la voz perdió esta parte de su energía (3 dB son la mitad):

| Sonido sobre la voz | 1-4 kHz | 4-12 kHz (agudos) |
|---|---|---|
| Canto de pájaros, pasos, el tictac de un reloj | de 0,4 a 1,5 dB | de 0,3 a 2,2 dB |
| Un tintineo | de 0,3 a 0,6 dB | de 1,5 a 1,6 dB \* |
| Una campana | 1,9 dB | 0,6 dB |
| Una campana 6 dB más fuerte que la voz | 3,5 dB | de 3,2 a 6,3 dB |
| Aplausos y vítores, tan fuertes como la voz | 5,0 dB de media (de 3,4 a 6,8) | 2,5 dB de media (de 0,5 a 4,7) \* |
| Ruido blanco | 2,9 dB | 11,1 dB |

\* Solo hasta 5 kHz, donde termina la voz en la grabación del estadio. No se ha probado qué les hacen los aplausos a los agudos de una grabación moderna.

Cuanto más fuerte es el sonido que sobra y más espacio ocupa en la imagen, más pierde la voz. Por debajo de 1 kHz fueron 2 dB como máximo. Son medias de todo el tramo tratado: algunas consonantes pueden perder mucho más. Los valores se calcularon atenuando de la misma manera la grabación limpia de la voz; nadie los ha juzgado de oído.

En la narración, DeepFilterNet 3 respetó más los agudos: se perdieron 0,6 dB con la campana más fuerte y 3,4 dB con el ruido blanco. Si los agudos te importan más que eliminar hasta el último resto de ruido, añade `--hz LOW:HIGH`: la herramienta no toca entonces las demás frecuencias, y lo que haya en ellas del sonido que sobra también se queda.

## Instalación

Necesitas [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (o Python 3.10 o posterior con numpy) y una [clave de la API de Gemini](https://aistudio.google.com/apikey) con la facturación activada, porque los modelos de imagen de Google no tienen nivel gratuito. [Sin clave](#adónde-van-las-imágenes) puedes editar tú las imágenes.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

El instalador (necesita Node.js) pregunta para qué agente es la skill. También puedes instalarla como plugin, igualmente con una sola línea:

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

Después, pídeselo al agente: *«Quita los aplausos de speech.wav»*. El agente mira la imagen, describe el sonido, lo borra y comprueba el resultado.

## En la línea de comandos

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. ¿Dónde está el sonido y qué aspecto tiene?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. Borrarlo: un --at por cada tramo
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

Obtienes `clean.wav`, `clean.removed.wav` con el sonido que se ha quitado y una imagen por tramo con BEFORE (antes), AFTER (después) y REMOVED (lo quitado). Si en REMOVED aparece la voz, la edición se ha llevado parte de ella.

La herramienta también se revisa a sí misma. Si el modelo ha redibujado una imagen, o si sus dos ediciones de una misma imagen se contradicen, rechaza el resultado y termina con el código de salida 3. Vuelve a ejecutar el mismo comando: solo se rehacen las ediciones dudosas.

Donde el sonido que sobra está solo, como un aplauso largo entre dos frases, escribe `--silence START:END` en lugar de `--at`. Ese tramo queda en silencio sin pasar por el modelo: no cuesta nada, y el modelo no puede llenarlo con una voz que nunca existió.

**Todo depende de la descripción.** «Quita los pájaros» no hizo nada (3,0 → 3,1 dB); en cambio, bastó con describir la forma de sus trazos y a qué altura aparecen para que desaparecieran (→ 15,6 dB; en este caso se tenía delante la imagen de la grabación limpia al describirlos). [SKILL.md](../skills/banana-audio/SKILL.md) explica qué aspecto tienen los sonidos habituales. Escribe la descripción en inglés: aquí todo se probó así.

## Adónde van las imágenes

| Tienes | Configura |
|---|---|
| Una clave de la API de Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (su clave de API) y `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Un gateway compatible con la API de Gemini | `GEMINI_API_KEY` (su clave) y `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Sin API | nada: añade `--by-hand`. La herramienta guarda las imágenes y el prompt y se detiene. Edita las imágenes en cualquier aplicación, ejecuta otra vez el mismo comando y continuará desde ahí |

`GOOGLE_API_KEY` solo se lee si `GEMINI_API_KEY` no está definida.

- **Coste:** unos 6 centavos de dólar por imagen con los [precios](https://ai.google.dev/gemini-api/docs/pricing) de Google de diciembre de 2026. Cada imagen se edita dos veces y se promedian los dos resultados, así que un tramo corto cuesta unos 12 centavos, y el ejemplo de arriba, 24. Si una ejecución se interrumpe, las imágenes terminadas se conservan y la siguiente continúa a partir de ellas.
- **Privacidad:** una imagen muestra 8,2 segundos de tu grabación, y un espectrograma puede volver a convertirse en habla comprensible. No envíes lo que no puedas compartir.
- **Probado** en Linux, a través de Vertex AI y de un gateway. Para la API de Gemini directa no había una clave válida a mano: el servidor de Google acepta el formato de la petición, y el resto de esa vía se probó con un servidor simulado.
- **Otros modelos:** en el más difícil de los tres tintineos (9,8 dB sin tratar, de 17 a 19 con Nano Banana 3), un intento con Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) dio 15,0. Una edición hecha con un modelo de imagen GPT dio 4,0: redibujó la imagen y dañó la voz. La herramienta rechaza una imagen así.

## Cómo funciona

1. Cada tramo se convierte en una o varias imágenes en escala de grises de 8,2 segundos y 0-12 kHz (sonido a 24 kHz, FFT de 1024 puntos, 80 dB de negro a blanco).
2. Nano Banana 3 borra la forma descrita, dos veces.
3. La diferencia entre la imagen de antes y la de después, promediada entre las dos ediciones y corregida por los cambios de brillo general, indica cuántos dB se atenúa cada punto. Esa ganancia se aplica al original con su frecuencia de muestreo completa, en todos los canales y conservando la fase de cada uno. Por encima de 12 kHz sigue la ganancia de 11-12 kHz.

Las grabaciones largas no son un problema: al modelo solo van las imágenes de 8,2 segundos alrededor de tus tramos. Procesar una hora en estéreo llevó menos de un minuto, sin contar el tiempo del modelo, y ocupó 3,5 GB de memoria.

También se puede convertir la propia imagen editada de nuevo en sonido, pero entonces toda la grabación es artificial.

`uv run tests/test_offline.py` comprueba todo esto sin llamar a ningún modelo.

## Créditos

- La idea es de [rikard_io](https://x.com/rikard_io/status/2130413584966365362): «¿Se puede usar Nano Banana 3 para editar audio? ¡Sí! ¿Se debería? Probablemente no».
- El discurso es de dominio público: el [sonido](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) es de la Biblioteca Presidencial John F. Kennedy y la [película](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv) que aparece en la demostración, de la NASA. El tintineo es [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/), de Qvantor, CC0; se mezcló para el segundo ejemplo. El plátano de la demostración es de [Noto Emoji](https://github.com/googlefonts/noto-emoji), de Google.
- Proyecto no afiliado a Google. [Licencia MIT](../LICENSE).
