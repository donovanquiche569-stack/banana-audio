# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español** · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

Borra un sonido concreto de una grabación (una campana, un tintineo, el canto de los pájaros, unos pasos) y conserva la voz.

Un espectrograma muestra el sonido como una imagen. Tú describes qué aspecto tiene en esa imagen el sonido que sobra; Nano Banana 3, el modelo de imagen de Google, lo borra ahí, y la imagen editada se usa como máscara sobre la grabación original. No se genera ningún sonido y la imagen nunca se convierte de nuevo en audio: la grabación solo se atenúa donde la imagen se oscureció, y todo lo que queda fuera de los tramos que indiques sigue exactamente igual.

![Antes, después y lo que se ha quitado](../examples/check.png)

*Un tintineo, añadido para esta demostración, suena sobre «We choose to go to the Moon» (Kennedy, 1962). Arriba: antes. En medio: después. Abajo: lo que se ha quitado. [Reproducir con sonido](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4) o [descargar](../examples/demo.mp4).*

Es una skill para agentes (Claude Code y otros agentes que leen `SKILL.md`) y también una herramienta de línea de comandos.

## Para qué sirve y para qué no

La puntuación indica cuánto se acerca el resultado a la grabación limpia, en dB (SI-SDR, cuanto más alto, mejor), para una voz a la que se le mezcló un sonido. Los reductores de ruido corrientes (`afftdn` de ffmpeg y el paquete de Python `noisereduce`) se usaron con el ajuste que mejor puntuación dio.

| Sonido sobre la voz | Sin tratar | banana-audio | Mejor reductor de ruido corriente |
|---|---|---|---|
| Un tintineo, tres veces (el ejemplo de arriba) | 7,2 | **18,3** | 7,2 |
| Una campana | 3,0 | **12,6** | 3,4 |
| Una campana 6 dB más fuerte que la voz | −6,0 | **9,3** | −6,0 |
| Canto de pájaros | 3,0 | **15,5** | 3,1 |
| Pasos | 3,0 | **11,5** | 7,0 |
| El tictac de un reloj | 6,0 | **8,6** | 7,0 |
| Ruido blanco | 8,0 | 13,0 | **14,0** |

Hay una sola grabación por fila, así que tómalo como orientación. Los resultados también varían un poco de una ejecución a otra: la puntuación del tintineo es la media de cuatro ejecuciones, de 18,0 a 19,1, y los archivos de `examples/` son de la ejecución de 19,1. Las demás grabaciones no están en este repositorio.

No es la herramienta adecuada para un siseo uniforme (usa un reductor de ruido), para música u otras personas hablando por debajo de la voz (usa un separador de stems) ni para añadir o restaurar sonido: cuando se le pidió rellenar un hueco, el modelo dibujó palabras que nadie había dicho. No se ha probado con multitudes, varios hablantes, sirenas ni viento.

## Instalación

Necesitas [ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/) (o Python 3.10 o posterior con numpy) y una [clave de la API de Gemini](https://aistudio.google.com/apikey) con la facturación activada, porque los modelos de imagen de Google no tienen nivel gratuito. [Sin clave](#adónde-van-las-imágenes) puedes editar tú las imágenes.

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

Esa es la carpeta de skills de Claude Code; otros agentes tienen la suya. Después, pídeselo al agente: *«Quita el tintineo de interview.wav»*. El agente mira la imagen, describe el sonido, lo borra y comprueba el resultado.

## En la línea de comandos

```bash
cd ~/.claude/skills/banana-audio

# 1. ¿Dónde está el sonido y qué aspecto tiene?
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. Borrarlo: un --at por cada tramo
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

Obtienes `clean.wav`, `clean.removed.wav` con el sonido que se ha quitado y una imagen por tramo con BEFORE (antes), AFTER (después) y REMOVED (lo quitado). Si en REMOVED aparece la voz, la edición se ha llevado parte de ella.

**Todo depende de la descripción.** «Quita los pájaros» no hizo nada (3,0 → 3,1 dB); en cambio, bastó con describir la forma de sus trazos y a qué altura aparecen para que desaparecieran (→ 15,6 dB; en este caso se tenía delante la imagen de la grabación limpia al describirlos). [SKILL.md](../SKILL.md) explica qué aspecto tienen los sonidos habituales. Escribe la descripción en inglés: aquí todo se probó así.

## Adónde van las imágenes

| Tienes | Configura |
|---|---|
| Una clave de la API de Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (su clave de API) y `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Un gateway compatible con la API de Gemini | `GEMINI_API_KEY` (su clave) y `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Sin API | nada: añade `--by-hand`. La herramienta guarda las imágenes y el prompt y se detiene. Edita las imágenes en cualquier aplicación, ejecuta otra vez el mismo comando y continuará desde ahí |

`GOOGLE_API_KEY` solo se lee si `GEMINI_API_KEY` no está definida.

- **Coste:** unos 6 centavos de dólar por imagen con los [precios](https://ai.google.dev/gemini-api/docs/pricing) de Google de diciembre de 2026. Cada imagen se edita dos veces y se promedia, así que un tramo corto cuesta unos 12 centavos. Si una ejecución se interrumpe, las imágenes terminadas se conservan y la siguiente continúa a partir de ellas.
- **Privacidad:** una imagen muestra 8,2 segundos de tu grabación, y un espectrograma puede volver a convertirse en habla comprensible. No envíes lo que no puedas compartir.
- **Probado** en Linux, a través de Vertex AI y de un gateway. Para la API de Gemini directa no había una clave válida a mano: el servidor de Google acepta el formato de la petición, y el resto de esa vía se probó con un servidor simulado.
- **Otros modelos:** en el más difícil de los tres tintineos (9,8 dB sin tratar, de 17 a 19 con Nano Banana 3), un intento con Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) dio 15,0. Una edición hecha con un modelo de imagen GPT dio 4,0: redibujó la imagen y dañó la voz. La herramienta avisa cuando eso ocurre.

## Cómo funciona

1. Cada tramo se convierte en una o varias imágenes en escala de grises de 8,2 segundos y 0-12 kHz (sonido a 24 kHz, FFT de 1024 puntos, 80 dB de negro a blanco).
2. Nano Banana 3 borra la forma descrita, dos veces.
3. La diferencia entre la imagen de antes y la de después, promediada entre las dos ediciones y corregida por los cambios de brillo general, indica cuántos dB se atenúa cada punto. Esa ganancia se aplica al original con su frecuencia de muestreo completa, en todos los canales y conservando la fase de cada uno. Por encima de 12 kHz sigue la ganancia de 11-12 kHz.

Las grabaciones largas no son un problema: al modelo solo van las imágenes de 8,2 segundos alrededor de tus tramos. Procesar una hora en estéreo llevó menos de un minuto, sin contar el tiempo del modelo, y ocupó 3,5 GB de memoria.

También se puede convertir la propia imagen editada de nuevo en sonido, pero entonces toda la grabación es artificial.

`uv run tests/test_offline.py` comprueba todo esto sin llamar a ningún modelo.

## Créditos

- La idea es de [rikard_io](https://x.com/rikard_io/status/2130413584966365362): «¿Se puede usar Nano Banana 3 para editar audio? ¡Sí! ¿Se debería? Probablemente no».
- El discurso es de [dominio público](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) (Biblioteca Presidencial John F. Kennedy). El tintineo es [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/), de Qvantor, CC0; se mezcló para este ejemplo.
- Proyecto no afiliado a Google. [Licencia MIT](../LICENSE).
