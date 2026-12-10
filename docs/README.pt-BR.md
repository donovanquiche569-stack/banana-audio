# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · **Português** · [Русский](README.ru.md)

Apaga um som específico de uma gravação (os aplausos e gritos da plateia, um sinal sonoro, o canto de pássaros, passos) e mantém todo o resto.

Um espectrograma mostra o som como uma imagem. Você descreve como o som indesejado aparece nessa imagem, o Nano Banana 3, modelo de imagem do Google, o apaga ali, e a imagem editada é usada como máscara sobre a gravação original. Nenhum som é gerado e a imagem nunca é convertida de volta em áudio: a gravação só é atenuada onde a imagem escureceu, e tudo o que fica fora dos trechos indicados permanece exatamente como estava.

![Antes, depois e o que foi removido](../examples/check.png)

*Os aplausos e gritos da plateia em “We choose to go to the Moon” (Kennedy, 1962). Eles estão na gravação original; nada foi adicionado. Em cima: a gravação original. No meio: depois. Embaixo: o que foi removido. [Ouvir](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) ou [baixar](../examples/demo.mp4).*

É uma skill para agentes (Claude Code, Codex, Antigravity e outros agentes que leem `SKILL.md`) e também uma ferramenta simples de linha de comando.

## Para que serve e para que não serve

Serve para tirar **um único** som e manter os outros. Onde ele fica por cima da voz, [a voz também perde alguma coisa](#quanto-a-voz-perde). Se só a voz deve ficar, use um redutor de ruído de voz com IA, como o [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet): é gratuito, roda no seu próprio computador e tira tudo menos a voz.

As notas dizem o quanto o resultado se aproxima da gravação limpa, em dB (SI-SDR, quanto maior, melhor), para uma voz à qual um som foi misturado. Os redutores de ruído clássicos (`afftdn` do ffmpeg e o pacote Python `noisereduce`) rodaram com a configuração de melhor nota; o DeepFilterNet 3, com a configuração padrão.

| Gravação | Som sobre a voz | Sem tratamento | banana-audio | Melhor redutor de ruído clássico | DeepFilterNet 3 |
|---|---|---|---|---|---|
| Estádio | Aplausos e gritos da plateia, tão altos quanto a voz | 1,4 | **7,0** | 4,7 | 5,5 |
| Estádio | Um sinal sonoro, três vezes | 7,2 | **18,3** | 7,2 | 10,8 |
| Narração | Um sino | 3,0 | 12,6 | 3,4 | **13,7** |
| Narração | Um sino 6 dB mais alto que a voz | −6,0 | 9,3 | −6,0 | **11,7** |
| Narração | Canto de pássaros | 3,0 | 15,5 | 3,1 | **17,3** |
| Narração | Passos | 3,0 | 11,5 | 7,0 | **17,4** |
| Narração | O tique-taque de um relógio | 6,0 | 8,6 | 7,0 | **11,6** |
| Narração | Ruído branco | 8,0 | 13,0 | 14,0 | **14,5** |

A gravação do estádio (o discurso de Kennedy) tem um som ambiente que deve ficar. O DeepFilterNet também o tira: entre as palavras, ele cai de −37 para −88 dB, enquanto o banana-audio o deixa como está. A narração não tem nada por trás da voz, e aí o DeepFilterNet ganha sempre.

Na linha dos aplausos, o barulho da plateia de outros momentos do discurso foi sobreposto a três trechos sem ele, e cada um foi limpo três vezes; a nota é a média. As outras linhas têm uma só gravação cada, então encare os números como uma referência aproximada. Os resultados também variam de uma execução para outra, às vezes muito: a nota do sinal sonoro é a média de quatro execuções, de 18,0 a 19,1; o sino mais alto teve 9,3 na primeira execução, que é a da tabela, e 4,1 na segunda. Os arquivos do sinal sonoro estão em [`examples/`](../examples); a narração não está neste repositório.

Também não é a ferramenta certa para tirar música ou a fala de outras pessoas por baixo da voz (use um separador de stems), nem para adicionar ou restaurar som: ao receber o pedido de preencher uma lacuna, o modelo desenhou palavras que ninguém disse. Vários falantes, sirenes e vento não foram testados.

### Quanto a voz perde

Onde o som indesejado fica por cima da voz, atenuá-lo leva junto uma parte da voz. Nos testes, a voz perdeu esta parte da sua energia (3 dB são a metade):

| Som sobre a voz | 1-4 kHz | 4-12 kHz (agudos) |
|---|---|---|
| Canto de pássaros, passos, o tique-taque de um relógio | 0,4 a 1,5 dB | 0,3 a 2,2 dB |
| Um sinal sonoro | 0,3 a 0,6 dB | 1,5 a 1,6 dB \* |
| Um sino | 1,9 dB | 0,6 dB |
| Um sino 6 dB mais alto que a voz | 3,5 dB | 3,2 a 6,3 dB |
| Aplausos e gritos da plateia, tão altos quanto a voz | 5,0 dB em média (3,4 a 6,8) | 2,5 dB em média (0,5 a 4,7) \* |
| Ruído branco | 2,9 dB | 11,1 dB |

\* Só até 5 kHz, onde a voz termina na gravação do estádio. Não foi testado o que os aplausos fazem com os agudos de uma gravação moderna.

Quanto mais alto é o som indesejado e quanto mais espaço ele ocupa na imagem, mais a voz perde. Abaixo de 1 kHz foram no máximo 2 dB. São médias de todo o trecho tratado: algumas consoantes podem perder muito mais. Os valores foram calculados atenuando do mesmo jeito a gravação limpa da voz; ninguém os avaliou de ouvido.

Na narração, o DeepFilterNet 3 preservou melhor os agudos: perda de 0,6 dB com o sino mais alto e de 3,4 dB com o ruído branco. Se os agudos importam mais para você do que eliminar até o último resto de ruído, acrescente `--hz LOW:HIGH`: a ferramenta então não mexe nas outras frequências, e o que houver nelas do som indesejado também fica.

## Instalação

Você precisa do [ffmpeg](https://ffmpeg.org/), do [uv](https://docs.astral.sh/uv/) (ou Python 3.10+ com numpy) e de uma [chave da API Gemini](https://aistudio.google.com/apikey) com faturamento ativado, porque os modelos de imagem do Google não têm camada gratuita. [Sem chave](#para-onde-vão-as-imagens), você mesmo pode editar as imagens.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

O instalador (precisa do Node.js) pergunta para qual agente é a skill. Também dá para instalar como plugin, igualmente com uma linha:

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

Depois é só pedir: *“Tire os aplausos de speech.wav.”* O agente olha a imagem, descreve o som, apaga e confere o resultado.

## Na linha de comando

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. Onde está o som e como ele aparece?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. Apagar: um --at para cada trecho
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

Você recebe `clean.wav`, `clean.removed.wav` com o som que foi retirado e uma imagem por trecho com BEFORE (antes), AFTER (depois) e REMOVED (removido). Se a voz aparecer em REMOVED, a edição levou parte dela.

A ferramenta também confere a si mesma. Se o modelo redesenhou uma imagem, ou se as duas edições da mesma imagem se contradizem, ela rejeita o resultado e termina com o código de saída 3. Execute o mesmo comando de novo: só as edições duvidosas são refeitas.

Onde o som indesejado está sozinho, como um aplauso longo entre duas frases, escreva `--silence START:END` em vez de `--at`. Esse trecho fica em silêncio sem passar pelo modelo: não custa nada, e o modelo não tem como desenhar ali uma voz que nunca existiu.

**Tudo depende da descrição.** “Tire os pássaros” não fez nada (3,0 → 3,1 dB); já descrever a forma dos traços e a altura em que aparecem na imagem fez com que sumissem (→ 15,6 dB; nesse caso, a imagem da gravação limpa estava à mão na hora de descrever). O [SKILL.md](../skills/banana-audio/SKILL.md) mostra como os sons comuns aparecem. Escreva a descrição em inglês: aqui tudo foi testado assim.

## Para onde vão as imagens

| Você tem | Defina |
|---|---|
| Uma chave da API Gemini | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` (a chave de API dele) e `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Um gateway compatível com a API Gemini | `GEMINI_API_KEY` (a chave dele) e `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| Nenhuma API | nada: acrescente `--by-hand`. A ferramenta grava as imagens e o prompt e para. Edite as imagens em qualquer aplicativo, rode o mesmo comando de novo e ele continua dali |

`GOOGLE_API_KEY` só é lida quando `GEMINI_API_KEY` não está definida.

- **Custo:** cerca de 6 centavos de dólar por imagem, pelos [preços](https://ai.google.dev/gemini-api/docs/pricing) do Google de dezembro de 2026. Cada imagem é editada duas vezes e tira-se a média, então um trecho curto custa cerca de 12 centavos, e o exemplo acima, 24. Se uma execução for interrompida, as imagens prontas ficam guardadas e a próxima continua a partir delas.
- **Privacidade:** uma imagem mostra 8,2 segundos da sua gravação, e um espectrograma pode ser convertido de volta em fala compreensível. Não envie o que você não pode compartilhar.
- **Testado** no Linux, via Vertex AI e via um gateway. Para a API Gemini direta não havia uma chave válida à mão: o servidor do Google aceita o formato da requisição, e o resto desse caminho foi testado com um servidor simulado.
- **Outros modelos:** no mais difícil dos três sinais sonoros (9,8 dB sem tratamento, 17 a 19 com o Nano Banana 3), uma tentativa com o Nano Banana 2.1 (`--model gemini-nano-banana-2.1`) deu 15,0. Uma edição feita com um modelo de imagem GPT deu 4,0: ele redesenhou a imagem e danificou a voz. A ferramenta rejeita uma imagem assim.

## Como funciona

1. Cada trecho vira uma ou mais imagens em tons de cinza de 8,2 segundos e 0-12 kHz (som a 24 kHz, FFT de 1024 pontos, 80 dB do preto ao branco).
2. O Nano Banana 3 apaga a forma descrita, duas vezes.
3. A diferença entre a imagem de antes e a de depois, em média entre as duas edições e com correção das mudanças no brilho geral, diz em quantos dB cada ponto é atenuado. Esse ganho é aplicado ao original na taxa de amostragem completa, em todos os canais, mantendo a fase de cada um. Acima de 12 kHz, segue o ganho de 11-12 kHz.

Gravações longas não são problema: só as imagens de 8,2 segundos em torno dos seus trechos vão para o modelo. Processar uma hora em estéreo levou menos de um minuto, fora o tempo do modelo, e usou 3,5 GB de memória.

Também dá para converter a própria imagem editada de volta em som, mas aí a gravação inteira passa a ser artificial.

`uv run tests/test_offline.py` confere tudo isso sem chamar nenhum modelo.

## Créditos

- A ideia é de [rikard_io](https://x.com/rikard_io/status/2130413584966365362): “Dá para usar o Nano Banana 3 para editar áudio? Dá! Deveria? Provavelmente não.”
- O discurso está em domínio público: o [som](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg) é da Biblioteca Presidencial John F. Kennedy, e o [filme](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv) usado na demonstração, da NASA. O sinal sonoro é [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/), de Qvantor, CC0; foi misturado para o segundo exemplo. A banana da demonstração é do [Noto Emoji](https://github.com/googlefonts/noto-emoji), do Google.
- Projeto sem vínculo com o Google. [Licença MIT](../LICENSE).
