# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · **Português** · [Русский](README.ru.md)

Apaga um som específico de uma gravação (um sino, um sinal sonoro, o canto de pássaros, passos) e mantém a voz.

Um espectrograma mostra o som como uma imagem. Você descreve como o som indesejado aparece nessa imagem, o Nano Banana 3, modelo de imagem do Google, o apaga ali, e a imagem editada é usada como máscara sobre a gravação original. Nenhum som é gerado e a imagem nunca é convertida de volta em áudio: a gravação só é atenuada onde a imagem escureceu, e tudo o que fica fora dos trechos indicados permanece exatamente como estava.

![Antes, depois e o que foi removido](../examples/check.png)

*Um sinal sonoro, adicionado para esta demonstração, toca sobre “We choose to go to the Moon” (Kennedy, 1962). Em cima: antes. No meio: depois. Embaixo: o que foi removido. [Ouvir](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4) ou [baixar](../examples/demo.mp4).*

É uma skill para agentes (Claude Code e outros agentes que leem `SKILL.md`) e também uma ferramenta simples de linha de comando.

## Para que serve e para que não serve

As notas dizem o quanto o resultado se aproxima da gravação limpa, em dB (SI-SDR, quanto maior, melhor), para uma voz à qual um som foi misturado. Os redutores de ruído comuns (`afftdn` do ffmpeg e o pacote Python `noisereduce`) rodaram com a configuração de melhor nota.

| Som sobre a voz | Sem tratamento | banana-audio | Melhor redutor de ruído comum |
|---|---|---|---|
| Um sinal sonoro, três vezes (o exemplo acima) | 7,2 | **18,3** | 7,2 |
| Um sino | 3,0 | **12,6** | 3,4 |
| Um sino 6 dB mais alto que a voz | −6,0 | **9,3** | −6,0 |
| Canto de pássaros | 3,0 | **15,5** | 3,1 |
| Passos | 3,0 | **11,5** | 7,0 |
| O tique-taque de um relógio | 6,0 | **8,6** | 7,0 |
| Ruído branco | 8,0 | 13,0 | **14,0** |

Há uma só gravação por linha, então encare como uma referência aproximada. Os resultados também variam um pouco de uma execução para outra: a nota do sinal sonoro é a média de quatro execuções, de 18,0 a 19,1, e os arquivos em `examples/` são da execução de 19,1. As outras gravações não estão neste repositório.

Não é a ferramenta certa para um chiado uniforme (use um redutor de ruído), para música ou outras pessoas falando por baixo da voz (use um separador de stems), nem para adicionar ou restaurar som: ao receber o pedido de preencher uma lacuna, o modelo desenhou palavras que ninguém disse. Multidões, vários falantes, sirenes e vento não foram testados.

## Instalação

Você precisa do [ffmpeg](https://ffmpeg.org/), do [uv](https://docs.astral.sh/uv/) (ou Python 3.10+ com numpy) e de uma [chave da API Gemini](https://aistudio.google.com/apikey) com faturamento ativado, porque os modelos de imagem do Google não têm camada gratuita. [Sem chave](#para-onde-vão-as-imagens), você mesmo pode editar as imagens.

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

Essa é a pasta de skills do Claude Code; outros agentes têm a sua. Depois é só pedir: *“Tire o sinal sonoro de interview.wav.”* O agente olha a imagem, descreve o som, apaga e confere o resultado.

## Na linha de comando

```bash
cd ~/.claude/skills/banana-audio

# 1. Onde está o som e como ele aparece?
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. Apagar: um --at para cada trecho
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

Você recebe `clean.wav`, `clean.removed.wav` com o som que foi retirado e uma imagem por trecho com BEFORE (antes), AFTER (depois) e REMOVED (removido). Se a voz aparecer em REMOVED, a edição levou parte dela.

**Tudo depende da descrição.** “Tire os pássaros” não fez nada (3,0 → 3,1 dB); já descrever a forma dos traços e a altura em que aparecem na imagem fez com que sumissem (→ 15,6 dB; nesse caso, a imagem da gravação limpa estava à mão na hora de descrever). O [SKILL.md](../SKILL.md) mostra como os sons comuns aparecem. Escreva a descrição em inglês: aqui tudo foi testado assim.

## Para onde vão as imagens

| Você tem | Defina |
|---|---|
| Uma chave da API Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (a chave de API dele) e `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Um gateway compatível com a API Gemini | `GEMINI_API_KEY` (a chave dele) e `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Nenhuma API | nada: acrescente `--by-hand`. A ferramenta grava as imagens e o prompt e para. Edite as imagens em qualquer aplicativo, rode o mesmo comando de novo e ele continua dali |

`GOOGLE_API_KEY` só é lida quando `GEMINI_API_KEY` não está definida.

- **Custo:** cerca de 6 centavos de dólar por imagem, pelos [preços](https://ai.google.dev/gemini-api/docs/pricing) do Google de dezembro de 2026. Cada imagem é editada duas vezes e tira-se a média, então um trecho curto custa cerca de 12 centavos. Se uma execução for interrompida, as imagens prontas ficam guardadas e a próxima continua a partir delas.
- **Privacidade:** uma imagem mostra 8,2 segundos da sua gravação, e um espectrograma pode ser convertido de volta em fala compreensível. Não envie o que você não pode compartilhar.
- **Testado** no Linux, via Vertex AI e via um gateway. Para a API Gemini direta não havia uma chave válida à mão: o servidor do Google aceita o formato da requisição, e o resto desse caminho foi testado com um servidor simulado.
- **Outros modelos:** no mais difícil dos três sinais sonoros (9,8 dB sem tratamento, 17 a 19 com o Nano Banana 3), uma tentativa com o Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) deu 15,0. Uma edição feita com um modelo de imagem GPT deu 4,0: ele redesenhou a imagem e danificou a voz. A ferramenta avisa quando isso acontece.

## Como funciona

1. Cada trecho vira uma ou mais imagens em tons de cinza de 8,2 segundos e 0-12 kHz (som a 24 kHz, FFT de 1024 pontos, 80 dB do preto ao branco).
2. O Nano Banana 3 apaga a forma descrita, duas vezes.
3. A diferença entre a imagem de antes e a de depois, em média entre as duas edições e com correção das mudanças no brilho geral, diz em quantos dB cada ponto é atenuado. Esse ganho é aplicado ao original na taxa de amostragem completa, em todos os canais, mantendo a fase de cada um. Acima de 12 kHz, segue o ganho de 11-12 kHz.

Gravações longas não são problema: só as imagens de 8,2 segundos em torno dos seus trechos vão para o modelo. Processar uma hora em estéreo levou menos de um minuto, fora o tempo do modelo, e usou 3,5 GB de memória.

Também dá para converter a própria imagem editada de volta em som, mas aí a gravação inteira passa a ser artificial.

`uv run tests/test_offline.py` confere tudo isso sem chamar nenhum modelo.

## Créditos

- A ideia é de [rikard_io](https://x.com/rikard_io/status/2130413584966365362): “Dá para usar o Nano Banana 3 para editar áudio? Dá! Deveria? Provavelmente não.”
- O discurso está em [domínio público](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) (Biblioteca Presidencial John F. Kennedy). O sinal sonoro é [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/), de Qvantor, CC0; foi misturado para este exemplo.
- Projeto sem vínculo com o Google. [Licença MIT](../LICENSE).
