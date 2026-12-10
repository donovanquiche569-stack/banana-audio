# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

녹음에서 특정한 소리 하나만(관중의 박수와 환호, 차임 소리, 새소리, 발소리) 지우고 나머지는 남깁니다.

스펙트로그램은 소리를 그림으로 보여 줍니다. 지우고 싶은 소리가 그 그림에서 어떻게 보이는지 설명하면, 구글의 이미지 모델 Nano Banana 3가 그림에서 그 소리를 지우고, 편집된 그림은 원본 녹음에 씌우는 마스크가 됩니다. 소리를 생성하지 않고, 그림을 다시 소리로 바꾸지도 않습니다. 그림이 어두워진 곳에서만 원본의 음량을 낮추며, 지정한 구간 밖은 샘플 하나도 바뀌지 않습니다.

![처리 전, 처리 후, 제거된 소리](../examples/check.png)

*케네디의 "We choose to go to the Moon"(1962)에 담긴 박수와 환호입니다. 원래 녹음에 있던 소리이며, 따로 섞은 것이 아닙니다. 위: 원래 녹음. 가운데: 처리 후. 아래: 제거된 소리. [소리와 함께 재생](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4) 또는 [다운로드](../examples/demo.mp4).*

Claude Code, Codex, Antigravity를 비롯해 `SKILL.md`를 읽는 에이전트용 스킬이며, 명령줄 도구로도 쓸 수 있습니다.

## 잘하는 것과 못하는 것

**소리 하나만** 지우고 나머지를 남기는 일에 맞습니다. 지우려는 소리가 목소리와 겹친 곳에서는 [목소리도 일부 깎입니다](#목소리는-얼마나-깎이나). 목소리만 남기고 싶다면 [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) 같은 AI 음성 노이즈 제거 도구를 쓰세요. 무료이고, 내 컴퓨터에서 돌아가며, 목소리 외의 소리를 모두 없앱니다.

점수는 결과가 깨끗한 원본에 얼마나 가까운지를 dB로 나타냅니다(SI-SDR, 높을수록 좋음). 목소리에 다른 소리를 섞은 뒤 제거해서 측정했습니다. 기존 방식의 노이즈 제거 도구(ffmpeg의 `afftdn`과 Python 패키지 `noisereduce`)는 점수가 가장 잘 나온 설정으로, DeepFilterNet 3는 기본 설정으로 실행했습니다.

| 녹음 | 목소리에 겹친 소리 | 처리 안 함 | banana-audio | 가장 나은 기존 방식 도구 | DeepFilterNet 3 |
|---|---|---|---|---|---|
| 경기장 | 목소리만큼 큰 박수와 환호 | 1.4 | **7.0** | 4.7 | 5.5 |
| 경기장 | 차임 소리, 세 번 | 7.2 | **18.3** | 7.2 | 10.8 |
| 내레이션 | 종소리 | 3.0 | 12.6 | 3.4 | **13.7** |
| 내레이션 | 목소리보다 6 dB 큰 종소리 | −6.0 | 9.3 | −6.0 | **11.7** |
| 내레이션 | 새소리 | 3.0 | 15.5 | 3.1 | **17.3** |
| 내레이션 | 발소리 | 3.0 | 11.5 | 7.0 | **17.4** |
| 내레이션 | 시계 초침 소리 | 6.0 | 8.6 | 7.0 | **11.6** |
| 내레이션 | 백색 소음 | 8.0 | 13.0 | 14.0 | **14.5** |

경기장 녹음(케네디의 연설)에는 남겨 두어야 할 현장음이 있습니다. DeepFilterNet은 그것까지 없애서, 말과 말 사이의 소리가 −37 dB에서 −88 dB로 떨어집니다. banana-audio는 그대로 둡니다. 내레이션에는 목소리 말고는 아무 소리도 없으며, 이때는 모든 항목에서 DeepFilterNet이 앞섭니다.

박수와 환호의 점수는 연설의 다른 대목에 나오는 박수와 환호를 그런 소리가 없는 세 구간에 겹친 뒤, 구간마다 세 번씩 처리해서 얻은 평균입니다. 나머지 행은 행마다 녹음이 하나뿐이니 대략적인 참고로 봐 주세요. 실행할 때마다 결과도 다르며, 차이가 클 때도 있습니다. 차임 소리의 점수는 네 번 실행한 평균입니다(18.0에서 19.1 사이). 목소리보다 큰 종소리는 첫 번째 실행에서 9.3(표의 값), 두 번째 실행에서 4.1이 나왔습니다. 차임 소리 파일은 [`examples/`](../examples)에 있고, 내레이션 녹음은 이 저장소에 없습니다.

목소리 뒤의 음악이나 다른 사람의 말을 떼어 내는 일(음원 분리 도구를 쓰세요), 소리를 더하거나 복원하는 일에도 맞지 않습니다. 빈 곳을 채워 달라고 하자 모델은 아무도 한 적 없는 말을 그렸습니다. 여러 화자, 사이렌, 바람 소리는 시험하지 않았습니다.

### 목소리는 얼마나 깎이나

지우려는 소리가 목소리와 겹쳐 있으면, 그 소리를 낮출 때 목소리도 함께 깎입니다. 시험에서 사라진 목소리의 에너지는 다음과 같습니다(3 dB면 절반).

| 목소리에 겹친 소리 | 1~4 kHz | 4~12 kHz(고음역) |
|---|---|---|
| 새소리, 발소리, 시계 초침 소리 | 0.4~1.5 dB | 0.3~2.2 dB |
| 차임 소리 | 0.3~0.6 dB | 1.5~1.6 dB \* |
| 종소리 | 1.9 dB | 0.6 dB |
| 목소리보다 6 dB 큰 종소리 | 3.5 dB | 3.2~6.3 dB |
| 목소리만큼 큰 박수와 환호 | 평균 5.0 dB(3.4~6.8) | 평균 2.5 dB(0.5~4.7) \* |
| 백색 소음 | 2.9 dB | 11.1 dB |

\* 5 kHz까지만 잰 값입니다. 경기장 녹음의 목소리가 그쯤에서 끝나기 때문입니다. 박수가 요즘 녹음의 고음역에 얼마나 영향을 주는지는 시험하지 않았습니다.

지우려는 소리가 클수록, 또 그림을 넓게 채울수록 목소리가 더 많이 깎입니다. 1 kHz 아래에서는 최대 2 dB였습니다. 표의 값은 처리한 구간 전체의 평균이며, 자음에 따라서는 훨씬 더 많이 깎일 수 있습니다. 깨끗한 목소리 녹음을 같은 방식으로 낮춰서 계산한 값이고, 귀로 들어 평가한 사람은 아직 없습니다.

내레이션의 고음역은 DeepFilterNet 3가 더 잘 남겼습니다. 손실은 목소리보다 큰 종소리에서 0.6 dB, 백색 소음에서 3.4 dB였습니다. 잡음을 끝까지 지우는 것보다 고음역이 더 중요하다면 `--hz LOW:HIGH`를 붙이세요. 그 범위 밖의 주파수는 건드리지 않으며, 거기에 있는 원치 않는 소리도 남습니다.

## 설치

[ffmpeg](https://ffmpeg.org/), [uv](https://docs.astral.sh/uv/)(또는 numpy가 설치된 Python 3.10 이상), 그리고 결제가 설정된 [Gemini API 키](https://aistudio.google.com/apikey)가 필요합니다. 구글의 이미지 모델에는 무료 등급이 없습니다. 키가 없으면 [그림을 직접 편집](#그림을-보내는-곳)할 수 있습니다.

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

설치 프로그램(Node.js 필요)이 어느 에이전트에 설치할지 묻습니다. 플러그인으로 설치할 수도 있으며, 이것도 한 줄이면 됩니다.

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

그런 다음 "speech.wav에서 박수 소리를 지워 줘"라고 말하면 됩니다. 에이전트가 그림을 보고, 소리를 묘사하고, 지운 뒤 결과를 확인합니다.

## 명령줄에서 쓰기

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. 소리는 어디에 있고, 어떻게 보이는가?
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. 지우기: 구간마다 --at 하나
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

`clean.wav`와 제거된 소리가 담긴 `clean.removed.wav`, 그리고 구간마다 BEFORE(처리 전), AFTER(처리 후), REMOVED(제거된 소리)를 보여 주는 그림 한 장이 만들어집니다. REMOVED에 목소리가 보이면 목소리도 일부 깎인 것입니다.

도구는 스스로 결과를 점검하기도 합니다. 모델이 그림을 새로 그렸거나 같은 그림을 두 번 편집한 결과가 서로 어긋나면, 결과를 불합격 처리하고 종료 상태 3으로 끝납니다. 같은 명령을 다시 실행하면 의심스러운 편집만 새로 합니다.

지우려는 소리만 있는 구간(두 문장 사이의 긴 박수 등)에는 `--at` 대신 `--silence START:END`를 쓰세요. 그 구간은 모델 없이 무음이 되고 비용도 들지 않습니다. 모델에 맡기면 아무도 내지 않은 목소리를 그려 넣을 수 있습니다.

**모든 것은 묘사에 달려 있습니다.** "새소리를 지워 줘"로는 아무 변화가 없었지만(3.0 → 3.1 dB), 새소리의 획 모양과 높이를 묘사하자 지워졌습니다(→ 15.6 dB, 이때는 깨끗한 녹음의 그림을 보면서 묘사했습니다). 흔한 소리가 어떻게 보이는지는 [SKILL.md](../skills/banana-audio/SKILL.md)에 정리되어 있습니다. 묘사는 영어로 쓰세요. 여기 있는 시험은 모두 영어로 했습니다.

## 그림을 보내는 곳

| 가진 것 | 설정 |
|---|---|
| Gemini API 키 | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY`(Vertex의 API 키)와 `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| Gemini API와 호환되는 게이트웨이 | `GEMINI_API_KEY`(게이트웨이의 키)와 `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| API 없음 | 설정할 것 없이 `--by-hand`를 붙입니다. 도구가 그림과 프롬프트를 저장하고 멈추면, 원하는 앱에서 그림을 편집한 뒤 같은 명령을 다시 실행하세요. 이어서 진행합니다 |

`GOOGLE_API_KEY`는 `GEMINI_API_KEY`가 없을 때만 읽습니다.

- **비용:** 2026년 12월 구글 [가격](https://ai.google.dev/gemini-api/docs/pricing) 기준으로 그림 한 장 편집에 약 6센트(미국 달러)입니다. 한 장을 두 번 편집해 평균하므로 짧은 구간 하나에 약 12센트, 위의 예는 24센트입니다. 중간에 끊겨도 끝난 그림은 남아 있고, 다음 실행이 거기서 이어집니다.
- **개인정보:** 그림 한 장에는 녹음 8.2초가 담기며, 스펙트로그램은 알아들을 수 있는 말로 되돌릴 수 있습니다. 공유하면 안 되는 녹음은 보내지 마세요.
- **시험한 환경:** Linux에서 Vertex AI와 게이트웨이를 통해 시험했습니다. 일반 Gemini API는 쓸 수 있는 키가 없어, 구글 서버가 요청 형식을 받아들이는 것까지 확인했고 나머지는 모의 서버로 시험했습니다.
- **다른 모델:** 세 번의 차임 소리 중 가장 어려운 곳(처리 안 함 9.8 dB, Nano Banana 3는 17에서 19)에서 Nano Banana 2.1(`--model gemini-nano-banana-2.1`)은 한 번 시도해 15.0이 나왔습니다. GPT 이미지 모델로 편집한 결과는 4.0이었습니다. 그림을 새로 그려 목소리를 손상시켰기 때문입니다. 도구는 이런 그림을 불합격 처리합니다.

## 작동 방식

1. 각 구간을 8.2초, 0~12 kHz의 회색조 그림 한 장 이상으로 만듭니다(24 kHz 소리, 1024포인트 FFT, 검정에서 흰색까지 80 dB).
2. Nano Banana 3가 묘사된 모양을 두 번 지웁니다.
3. 편집 전후 그림의 차이를 두 번의 편집에 대해 평균하고 전체 밝기의 변화를 보정하면, 각 지점을 몇 dB 낮출지 정해집니다. 이 게인을 원래 샘플레이트 그대로, 각 채널의 위상을 유지하면서 모든 채널에 적용합니다. 12 kHz 위쪽은 11~12 kHz의 게인을 따릅니다.

긴 녹음도 괜찮습니다. 모델에는 지정한 구간 주변의 8.2초짜리 그림만 보냅니다. 한 시간짜리 스테레오를 처리하는 데 모델 시간을 빼고 1분이 채 걸리지 않았고, 메모리는 3.5 GB를 썼습니다.

편집된 그림 자체를 소리로 되돌릴 수도 있지만, 그러면 녹음 전체가 인공적인 소리가 됩니다.

`uv run tests/test_offline.py`는 모델을 호출하지 않고 이 모든 것을 점검합니다.

## 감사의 말

- 아이디어는 [rikard_io](https://x.com/rikard_io/status/2130413584966365362)에게서 왔습니다: "Nano Banana 3로 오디오를 편집할 수 있을까? 된다! 그래야 할까? 아마 아닐 것이다."
- 연설은 퍼블릭 도메인입니다. [음성](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)은 존 F. 케네디 대통령 도서관, 시연 영상에 쓰인 [필름](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv)은 NASA의 자료입니다. 차임 소리는 Qvantor의 [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)(CC0)이며, 두 번째 예를 위해 섞은 것입니다. 시연 영상의 바나나 그림은 구글의 [Noto Emoji](https://github.com/googlefonts/noto-emoji)에서 가져왔습니다.
- 구글과 관련이 없습니다. [MIT 라이선스](../LICENSE).
