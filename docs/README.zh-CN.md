# banana-audio

[English](../README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

从录音里只擦掉一种声音（全场的掌声欢呼、提示音、鸟叫、脚步声），其余的都留着。

声音可以画成一张图，叫频谱图。你描述要去掉的声音在图上长什么样，谷歌的图像模型 Nano Banana 3 把它从图上擦掉，工具再拿改好的图当遮罩，去压低原始录音。整个过程不生成任何声音，图也不会被转回声音：只有图上变暗的地方，原录音才会被压低；你指定的时段以外，一个采样都不动。

![处理前、处理后、被拿掉的部分](../examples/check.png)

*肯尼迪 1962 年「We choose to go to the Moon」现场的掌声和欢呼。它们本来就在原始录音里，不是混进去的。上：原录音。中：处理后。下：被拿掉的声音。[点这里听](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4)，打不开就[下载](../examples/demo.mp4)。*

它是一个 agent 技能（Claude Code、Codex、Antigravity，以及其他能读 `SKILL.md` 的 agent 都能用），也可以直接当命令行工具用。

## 适合什么，不适合什么

适合**只去掉一种声音**，其余的都留下。要去掉的声音盖住人声的地方，[人声也会损失一些](#人声会损失多少)。如果只想留下人声，用 [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) 这类 AI 语音降噪工具更合适：它免费，在自己电脑上就能跑，除了人声全部去掉。

分数表示结果和干净原声有多接近，单位 dB（SI-SDR），越高越好。测试方法是往人声里混进一种声音，再把它去掉。传统降噪用的是 ffmpeg 的 `afftdn` 和 Python 包 `noisereduce`，取它们调到最好时的成绩；DeepFilterNet 3 用默认设置。

| 录音 | 压在人声上的声音 | 不处理 | banana-audio | 表现最好的传统降噪 | DeepFilterNet 3 |
|---|---|---|---|---|---|
| 体育场 | 掌声和欢呼，和人声一样响 | 1.4 | **7.0** | 4.7 | 5.5 |
| 体育场 | 提示音，响三次 | 7.2 | **18.3** | 7.2 | 10.8 |
| 旁白 | 铃声 | 3.0 | 12.6 | 3.4 | **13.7** |
| 旁白 | 比人声响 6 dB 的铃声 | −6.0 | 9.3 | −6.0 | **11.7** |
| 旁白 | 鸟叫 | 3.0 | 15.5 | 3.1 | **17.3** |
| 旁白 | 脚步声 | 3.0 | 11.5 | 7.0 | **17.4** |
| 旁白 | 时钟滴答 | 6.0 | 8.6 | 7.0 | **11.6** |
| 旁白 | 白噪声 | 8.0 | 13.0 | 14.0 | **14.5** |

体育场那段是肯尼迪的演讲，带着现场的环境声，这是要留下的。DeepFilterNet 把它也一起去掉了：话与话之间的环境声从 −37 dB 掉到 −88 dB，banana-audio 则原样留着。旁白背后本来就什么都没有，这种情况 DeepFilterNet 每一项都领先。

掌声和欢呼那一行，是把演讲里别处的掌声欢呼叠到三段没有这些声音的人声上，每段各擦三次，取平均。其余每行只测了一段录音，当作大致参考。同样的命令，每次结果也有出入，有时差很多：提示音的分数是跑四次的平均，单次从 18.0 到 19.1；比人声响的铃声，表里是第一次的 9.3，第二次是 4.1。提示音的文件在 [`examples/`](../examples) 里，旁白录音没有放进仓库。

这些情况也不要用它：去掉人声底下的音乐或别人的说话声（用音源分离工具）、添加或修补声音。让它补一段缺失的语音，它画出来的是没人说过的话。多人说话、警报、风声都还没测过。

### 人声会损失多少

要去掉的声音盖住人声时，压低它，人声也会跟着少一些。测试里，人声的能量少了这么多（3 dB 就是少了一半）：

| 压在人声上的声音 | 1–4 kHz | 4–12 kHz（高频） |
|---|---|---|
| 鸟叫、脚步声、时钟滴答 | 0.4 到 1.5 dB | 0.3 到 2.2 dB |
| 提示音 | 0.3 到 0.6 dB | 1.5 到 1.6 dB \* |
| 铃声 | 1.9 dB | 0.6 dB |
| 比人声响 6 dB 的铃声 | 3.5 dB | 3.2 到 6.3 dB |
| 掌声和欢呼，和人声一样响 | 平均 5.0 dB（3.4 到 6.8） | 平均 2.5 dB（0.5 到 4.7） \* |
| 白噪声 | 2.9 dB | 11.1 dB |

\* 只算到 5 kHz，体育场那段录音的人声到那里就没了。掌声会让现代录音的高频损失多少，还没测过。

要去掉的声音越响、在图上铺得越满，人声损失越多。1 kHz 以下最多损失 2 dB。表里是处理过的那一整段的平均，个别辅音的损失会大得多。这些数字是把干净的人声录音照同样的方式压低算出来的，没有经过人耳评测。

旁白的高频，DeepFilterNet 3 损失得更少：比人声响的铃声 0.6 dB，白噪声 3.4 dB。如果你更在意高频，不求把杂音擦得一点不剩，可以加上 `--hz LOW:HIGH`：工具只动这个频率范围，范围以外一概不碰，落在那里的杂音也会留下。

## 安装

需要 [ffmpeg](https://ffmpeg.org/)、[uv](https://docs.astral.sh/uv/)（或者装了 numpy 的 Python 3.10 以上），以及一个开通了付费的 [Gemini API key](https://aistudio.google.com/apikey)，因为谷歌的图像模型没有免费额度。没有 key 也能用，[图片自己手动改](#图片发到哪里)就行。

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

安装程序（需要 Node.js）会问你装给哪个 agent。也可以当插件装，同样只要一行：

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

装好后直接说：「把 speech.wav 里的掌声去掉」。agent 会自己看图、描述、擦除，再检查结果。

## 命令行用法

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. 声音在哪里，长什么样？
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. 擦掉它，每一处写一个 --at
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

会得到 `clean.wav`、装着被拿掉的声音的 `clean.removed.wav`，以及每一处一张检查图，分 BEFORE（处理前）、AFTER（处理后）、REMOVED（被拿掉的）三格。REMOVED 里如果能看到人声的痕迹，说明人声也被擦掉了一部分。

工具也会自查。如果模型把图重画了一遍，或者同一张图的两次编辑对不上，它会判这次结果不合格，并以退出码 3 结束。把同一条命令再跑一遍就行，只会重做有问题的那几张。

如果某一段只有要去掉的声音，比如两句话之间长时间的掌声，就把那里的 `--at` 换成 `--silence START:END`。这一段会直接静音，不经过模型，也不花钱；交给模型的话，它可能会在那里画出原本不存在的人声。

**成败全看描述。** 只说「去掉鸟叫」完全没用（3.0 → 3.1 dB）；说清鸟叫在图上的笔画和高度，就擦掉了（→ 15.6 dB，这次写描述时手边有干净录音的图）。常见声音长什么样，[SKILL.md](../skills/banana-audio/SKILL.md) 里有一张表。描述请用英文写，这里的测试都是用英文做的。

## 图片发到哪里

| 你有什么 | 怎么设置 |
|---|---|
| Gemini API key | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` 填它的 API key，再加 `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/你的项目/locations/global/publishers/google` |
| 兼容 Gemini API 的网关 | `GEMINI_API_KEY` 填网关的 key，再加 `GOOGLE_GEMINI_BASE_URL=https://你的网关` |
| 什么接口都没有 | 不用设置，命令后面加 `--by-hand`。工具写出图片和提示词后停下，你用任何软件改好图，再跑一次同样的命令，它就接着往下走 |

没有设置 `GEMINI_API_KEY` 时，才会去读 `GOOGLE_API_KEY`。

- **费用：** 按谷歌 2026 年 12 月的[价格](https://ai.google.dev/gemini-api/docs/pricing)，每改一张图约 6 美分。每张图改两遍取平均，所以一处短声音约 12 美分，上面的例子 24 美分。中途断了，已改好的图会留着，重跑时接着用。
- **隐私：** 每张图包含 8.2 秒录音，而频谱图可以还原成听得懂的话。不能外传的录音不要发。
- **测过的环境：** Linux，通过 Vertex AI 和一个网关。直连 Gemini API 这条路手边没有可用的 key：谷歌的服务器接受这个请求格式，其余环节用模拟服务器测过。
- **换别的模型：** 在三次提示音里最难的那处（不处理 9.8 dB，Nano Banana 3 为 17 到 19），Nano Banana 2.1（`--model gemini-nano-banana-2.1`）试了一次，得 15.0。用 GPT 图像模型改的图只有 4.0：它把图重画了一遍，伤了人声。这样的图，工具会判不合格。

## 原理

1. 每个时段画成一张或几张灰度图，每张 8.2 秒、0–12 kHz（24 kHz 采样、1024 点 FFT，从黑到白是 80 dB）。
2. Nano Banana 3 按描述擦掉那个形状，擦两遍。
3. 两遍擦除各有一组前后差值，取平均并校正整体亮度的偏移后，就是每个位置该压低多少 dB。这个增益用在原始录音上：原采样率、每个声道、保留该声道原来的相位。12 kHz 以上沿用 11–12 kHz 的增益。

长录音没问题，只有你指定时段周围那几张 8.2 秒的图会发给模型。处理一小时的立体声，扣掉模型的时间不到一分钟，占 3.5 GB 内存。

直接把改好的图转回声音也行得通，但那样整段录音就都是合成的了。

`uv run tests/test_offline.py` 不调用模型，就能检查以上所有环节。

## 致谢

- 想法来自 [rikard_io](https://x.com/rikard_io/status/2130413584966365362)：「能用 Nano Banana 3 编辑音频吗？能！应该这么做吗？大概不应该。」
- 演讲属于公有领域：[声音](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)来自肯尼迪总统图书馆，演示视频里的[影像](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv)来自 NASA。提示音是 Qvantor 的 [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)，CC0，为第二个例子混进去的。演示视频里的香蕉来自谷歌的 [Noto Emoji](https://github.com/googlefonts/noto-emoji)。
- 本项目与谷歌没有隶属关系。[MIT 许可证](../LICENSE)。
