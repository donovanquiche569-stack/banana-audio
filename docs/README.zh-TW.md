# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

從錄音裡只擦掉一種聲音（全場的掌聲歡呼、提示音、鳥叫、腳步聲），其餘的都留著。

聲音可以畫成一張圖，叫做頻譜圖。你描述要去掉的聲音在圖上長什麼樣子，Google 的圖像模型 Nano Banana 3 會把它從圖上擦掉，工具再拿改好的圖當遮罩，去壓低原始錄音。整個過程不會生成任何聲音，圖也不會被轉回聲音：只有圖上變暗的地方，原錄音才會被壓低；你指定的時段以外，一個取樣點都不動。

![處理前、處理後、被拿掉的部分](../examples/check.png)

*甘迺迪 1962 年「We choose to go to the Moon」現場的掌聲和歡呼。它們本來就在原始錄音裡，不是混進去的。上：原錄音。中：處理後。下：被拿掉的聲音。[點這裡播放](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4)，或[直接下載](../examples/demo.mp4)。*

它是一個 agent 技能（Claude Code、Codex、Antigravity，以及其他能讀 `SKILL.md` 的 agent 都能用），也可以直接當命令列工具使用。

## 適合什麼，不適合什麼

適合**只去掉一種聲音**，其餘的都留下。要去掉的聲音蓋住人聲的地方，[人聲也會損失一些](#人聲會損失多少)。如果只想留下人聲，用 [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) 這類 AI 語音降噪工具更合適：它免費，在自己的電腦上就能跑，除了人聲全部去掉。

分數表示結果和乾淨原聲有多接近，單位 dB（SI-SDR），越高越好。測試方法是在人聲裡混進一種聲音，再把它去掉。傳統降噪用的是 ffmpeg 的 `afftdn` 和 Python 套件 `noisereduce`，取它們調到最好時的成績；DeepFilterNet 3 用預設值。

| 錄音 | 壓在人聲上的聲音 | 不處理 | banana-audio | 表現最好的傳統降噪 | DeepFilterNet 3 |
|---|---|---|---|---|---|
| 體育場 | 掌聲和歡呼，和人聲一樣大 | 1.4 | **7.0** | 4.7 | 5.5 |
| 體育場 | 提示音，響三次 | 7.2 | **18.3** | 7.2 | 10.8 |
| 旁白 | 鈴聲 | 3.0 | 12.6 | 3.4 | **13.7** |
| 旁白 | 比人聲大 6 dB 的鈴聲 | −6.0 | 6.7 | −6.0 | **11.7** |
| 旁白 | 鳥叫 | 3.0 | 15.5 | 3.1 | **17.3** |
| 旁白 | 腳步聲 | 3.0 | 11.5 | 7.0 | **17.4** |
| 旁白 | 時鐘滴答聲 | 6.0 | 8.6 | 7.0 | **11.6** |
| 旁白 | 白噪音 | 8.0 | 13.0 | 14.0 | **14.5** |

體育場那段是甘迺迪的演講，帶著現場的環境音，這是要留下的。DeepFilterNet 把它也一起去掉了：話與話之間的環境音從 −37 dB 掉到 −88 dB，banana-audio 則原樣留著。旁白背後本來就什麼都沒有，這種情況 DeepFilterNet 每一項都領先。

掌聲和歡呼那一列，是把演講裡別處的掌聲歡呼疊到三段沒有這些聲音的人聲上，每段各擦三次，取平均。其餘每一列只測了一段錄音，當作大致參考。同樣的指令，每次結果也有出入，有時差很多：提示音的分數是執行四次的平均，單次從 18.0 到 19.1；比人聲大的鈴聲是執行兩次的平均，一次 9.3，一次 4.1。提示音的檔案在 [`examples/`](../examples) 裡，旁白錄音沒有放進儲存庫。

這些情況也不要用它：去掉人聲底下的音樂或別人的說話聲（用音源分離工具）、加入或修補聲音。讓它補一段缺失的語音，它畫出來的是沒有人說過的話。多人說話、警報聲、風聲都還沒測過。

### 人聲會損失多少

要去掉的聲音蓋住人聲時，壓低它，人聲也會跟著少一些。測試裡，人聲的能量少了這麼多（3 dB 就是少了一半）：

| 壓在人聲上的聲音 | 1–4 kHz | 4–12 kHz（高頻） |
|---|---|---|
| 鳥叫、腳步聲、時鐘滴答聲 | 0.4 到 1.5 dB | 0.3 到 2.2 dB |
| 提示音 | 0.3 到 0.6 dB | 1.5 到 1.6 dB \* |
| 鈴聲 | 1.9 dB | 0.6 dB |
| 比人聲大 6 dB 的鈴聲 | 3.5 dB | 3.2 到 6.3 dB |
| 掌聲和歡呼，和人聲一樣大 | 平均 5.0 dB（3.4 到 6.8） | 平均 2.5 dB（0.5 到 4.7） \* |
| 白噪音 | 2.9 dB | 11.1 dB |

\* 只算到 5 kHz，體育場那段錄音的人聲到那裡就沒了。掌聲會讓現代錄音的高頻損失多少，還沒測過。

要去掉的聲音越大、在圖上鋪得越滿，人聲損失越多。1 kHz 以下最多損失 2 dB。表裡是處理過的那一整段的平均，個別子音的損失會大得多。這些數字是把乾淨的人聲錄音用同樣的方式壓低後算出來的，沒有經過人耳評測。

旁白的高頻，DeepFilterNet 3 損失得更少：比人聲大的鈴聲 0.6 dB，白噪音 3.4 dB。如果你更在意高頻，不求把雜音擦得一點不剩，可以加上 `--hz LOW:HIGH`：工具只動這個頻率範圍，範圍以外一概不碰，落在那裡的雜音也會留下。

## 安裝

需要 [ffmpeg](https://ffmpeg.org/)、[uv](https://docs.astral.sh/uv/)（或裝了 numpy 的 Python 3.10 以上），以及一個已啟用計費的 [Gemini API key](https://aistudio.google.com/apikey)，因為 Google 的圖像模型沒有免費額度。沒有 key 也能用，[圖片自己手動改](#圖片傳到哪裡)就行。

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

安裝程式（需要 Node.js）會問你要裝給哪個 agent。也可以當外掛裝，同樣只要一行：

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

裝好後直接說：「把 speech.wav 裡的掌聲去掉」。agent 會自己看圖、描述、擦除，再檢查結果。

## 命令列用法

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. 聲音在哪裡，長什麼樣子？
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. 擦掉它，每一處寫一個 --at
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

會得到 `clean.wav`、裝著被拿掉的聲音的 `clean.removed.wav`，以及每一處一張檢查圖，分 BEFORE（處理前）、AFTER（處理後）、REMOVED（被拿掉的）三格。REMOVED 裡如果看得到人聲的痕跡，表示人聲也被擦掉了一部分。

工具也會自我檢查。如果模型把圖重畫了一遍，或者同一張圖的兩次編輯對不上，它會判定這次結果不合格，並以結束代碼 3 結束。把同一條命令再跑一遍就行，只會重做有問題的那幾張。

如果某一段只有要去掉的聲音，比如兩句話之間長時間的掌聲，就把那裡的 `--at` 換成 `--silence START:END`。這一段會直接靜音，不經過模型，也不花錢；交給模型的話，它可能會在那裡畫出原本不存在的人聲。

**成敗全看描述。** 只說「去掉鳥叫」完全沒用（3.0 → 3.1 dB）；說清楚鳥叫在圖上的筆畫和高度，就擦掉了（→ 15.6 dB，這次寫描述時手邊有乾淨錄音的圖）。常見聲音長什麼樣子，[SKILL.md](../skills/banana-audio/SKILL.md) 裡有一張表。描述請用英文寫，這裡的測試都是用英文做的。

## 圖片傳到哪裡

| 你有什麼 | 怎麼設定 |
|---|---|
| Gemini API key | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` 填它的 API key，再加 `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| 相容 Gemini API 的 gateway | `GEMINI_API_KEY` 填 gateway 的 key，再加 `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| 什麼 API 都沒有 | 不用設定，指令後面加 `--by-hand`。工具寫出圖片和提示詞後停下，你用任何軟體改好圖，再執行一次同樣的指令，它就會接著往下走 |

沒有設定 `GEMINI_API_KEY` 時，才會去讀 `GOOGLE_API_KEY`。

- **費用：** 按 Google 2026 年 12 月的[價格](https://ai.google.dev/gemini-api/docs/pricing)，每改一張圖約 6 美分。每張圖改兩遍取平均，所以一處短聲音約 12 美分，上面的例子 24 美分。中途斷了，已改好的圖會留著，重新執行時接著用。
- **隱私：** 每張圖包含 8.2 秒錄音，而頻譜圖可以還原成聽得懂的話。不能外流的錄音不要上傳。
- **測過的環境：** Linux，透過 Vertex AI 和一個 gateway。直接使用 Gemini API 的方式，手邊沒有可用的 key：Google 的伺服器接受這個請求格式，其餘環節用模擬伺服器測過。
- **換別的模型：** 在三次提示音裡最難的那處（不處理 9.8 dB，Nano Banana 3 為 17 到 19），Nano Banana 2.1（`--model gemini-nano-banana-2.1`）試了一次，得 15.0。用 GPT 圖像模型改的圖只有 4.0：它把圖重畫了一遍，傷了人聲。這樣的圖，工具會判定不合格。

## 原理

1. 每個時段畫成一張或幾張灰階圖，每張 8.2 秒、0–12 kHz（24 kHz 取樣、1024 點 FFT，從黑到白是 80 dB）。
2. Nano Banana 3 按描述擦掉那個形狀，擦兩遍。
3. 兩遍擦除各有一組前後差值，取平均並校正整體亮度的偏移後，就是每個位置該壓低多少 dB。這個增益用在原始錄音上：原取樣率、每個聲道、保留該聲道原來的相位。12 kHz 以上沿用 11–12 kHz 的增益。

長錄音沒問題，只有你指定時段周圍那幾張 8.2 秒的圖會傳給模型。處理一小時的立體聲，扣掉模型的時間不到一分鐘，占 3.5 GB 記憶體。

直接把改好的圖轉回聲音也行得通，但那樣整段錄音就都是合成的了。

`uv run tests/test_offline.py` 不呼叫模型，就能檢查以上所有環節。

## 致謝

- 想法來自 [rikard_io](https://x.com/rikard_io/status/2130413584966365362)：「能用 Nano Banana 3 編輯音訊嗎？能！應該這麼做嗎？大概不應該。」
- 演講屬於公有領域：[聲音](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)來自甘迺迪總統圖書館，示範影片裡的[影像](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv)來自 NASA。提示音是 Qvantor 的 [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)，CC0，為第二個例子混進去的。示範影片裡的香蕉來自 Google 的 [Noto Emoji](https://github.com/googlefonts/noto-emoji)。
- 本專案與 Google 沒有隸屬關係。[MIT 授權條款](../LICENSE)。
