# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

從錄音裡只擦掉一種聲音（鈴聲、提示音、鳥叫、腳步聲），人聲保留。

聲音可以畫成一張圖，叫做頻譜圖。你描述要去掉的聲音在圖上長什麼樣子，Google 的圖像模型 Nano Banana 3 會把它從圖上擦掉，工具再拿改好的圖當遮罩，去壓低原始錄音。整個過程不會生成任何聲音，圖也不會被轉回聲音：只有圖上變暗的地方，原錄音才會被壓低；你指定的時段以外，一個取樣點都不動。

![處理前、處理後、被拿掉的部分](../examples/check.png)

*為了示範，在甘迺迪 1962 年的「We choose to go to the Moon」這句話上混進了一串提示音。上：處理前。中：處理後。下：被拿掉的聲音。[點這裡播放](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4)，或[直接下載](../examples/demo.mp4)。*

它是一個 agent 技能（Claude Code，以及其他能讀 `SKILL.md` 的 agent 都能用），也可以直接當命令列工具使用。

## 適合什麼，不適合什麼

分數表示結果和乾淨原聲有多接近，單位 dB（SI-SDR），越高越好。測試方法是在人聲裡混進一種聲音，再把它去掉。一般降噪用的是 ffmpeg 的 `afftdn` 和 Python 套件 `noisereduce`，取它們調到最好時的成績。

| 壓在人聲上的聲音 | 不處理 | banana-audio | 表現最好的一般降噪 |
|---|---|---|---|
| 提示音，響三次（就是上面的例子） | 7.2 | **18.3** | 7.2 |
| 鈴聲 | 3.0 | **12.6** | 3.4 |
| 比人聲大 6 dB 的鈴聲 | −6.0 | **9.3** | −6.0 |
| 鳥叫 | 3.0 | **15.5** | 3.1 |
| 腳步聲 | 3.0 | **11.5** | 7.0 |
| 時鐘滴答聲 | 6.0 | **8.6** | 7.0 |
| 白噪音 | 8.0 | 13.0 | **14.0** |

每一列只測了一段錄音，當作大致參考。同樣的指令每次結果也略有出入：提示音的分數是執行四次的平均，單次從 18.0 到 19.1，`examples/` 裡放的是 19.1 那次的檔案。其他幾段錄音沒有放進儲存庫。

這些情況不要用它：均勻的底噪（用降噪軟體）、人聲底下的音樂或別人說話（用音源分離工具）、添加或修補聲音。讓它補一段缺失的語音，它畫出來的是沒有人說過的話。人群、多人說話、警報聲、風聲都還沒測過。

## 安裝

需要 [ffmpeg](https://ffmpeg.org/)、[uv](https://docs.astral.sh/uv/)（或裝了 numpy 的 Python 3.10 以上），以及一個已啟用計費的 [Gemini API key](https://aistudio.google.com/apikey)，因為 Google 的圖像模型沒有免費額度。沒有 key 也能用，[圖片自己手動改](#圖片傳到哪裡)就行。

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

這是 Claude Code 的技能目錄；用別的 agent，就放到它自己的技能目錄裡。裝好後直接說：「把 interview.wav 裡的提示音去掉」。agent 會自己看圖、描述、擦除，再檢查結果。

## 命令列用法

```bash
cd ~/.claude/skills/banana-audio

# 1. 聲音在哪裡，長什麼樣子？
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. 擦掉它，每一處寫一個 --at
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

會得到 `clean.wav`、裝著被拿掉的聲音的 `clean.removed.wav`，以及每一處一張檢查圖，分 BEFORE（處理前）、AFTER（處理後）、REMOVED（被拿掉的）三格。REMOVED 裡如果看得到人聲的痕跡，表示人聲也被擦掉了一部分。

**成敗全看描述。** 只說「去掉鳥叫」完全沒用（3.0 → 3.1 dB）；說清楚鳥叫在圖上的筆畫和高度，就擦掉了（→ 15.6 dB，這次寫描述時手邊有乾淨錄音的圖）。常見聲音長什麼樣子，[SKILL.md](../SKILL.md) 裡有一張表。描述請用英文寫，這裡的測試都是用英文做的。

## 圖片傳到哪裡

| 你有什麼 | 怎麼設定 |
|---|---|
| Gemini API key | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` 填它的 API key，再加 `GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` |
| 相容 Gemini API 的 gateway | `GEMINI_API_KEY` 填 gateway 的 key，再加 `GOOGLE_GEMINI_BASE_URL=https://your.gateway` |
| 什麼 API 都沒有 | 不用設定，指令後面加 `--by-hand`。工具寫出圖片和提示詞後停下，你用任何軟體改好圖，再執行一次同樣的指令，它就會接著往下走 |

沒有設定 `GEMINI_API_KEY` 時，才會去讀 `GOOGLE_API_KEY`。

- **費用：** 按 Google 2026 年 12 月的[價格](https://ai.google.dev/gemini-api/docs/pricing)，每改一張圖約 6 美分。每張圖改兩遍取平均，所以一處短聲音約 12 美分。中途斷了，已改好的圖會留著，重新執行時接著用。
- **隱私：** 每張圖包含 8.2 秒錄音，而頻譜圖可以還原成聽得懂的話。不能外流的錄音不要上傳。
- **測過的環境：** Linux，透過 Vertex AI 和一個 gateway。直接使用 Gemini API 的方式，手邊沒有可用的 key：Google 的伺服器接受這個請求格式，其餘環節用模擬伺服器測過。
- **換別的模型：** 在三次提示音裡最難的那處（不處理 9.8 dB，Nano Banana 3 為 17 到 19），Nano Banana 2.1（`--model gemini-nano-banana-2.1`）試了一次，得 15.0。用 GPT 圖像模型改的圖只有 4.0：它把圖重畫了一遍，傷了人聲。遇到這種情況工具會警告。

## 原理

1. 每個時段畫成一張或幾張灰階圖，每張 8.2 秒、0–12 kHz（24 kHz 取樣、1024 點 FFT，從黑到白是 80 dB）。
2. Nano Banana 3 按描述擦掉那個形狀，擦兩遍。
3. 兩遍擦除各有一組前後差值，取平均並校正整體亮度的偏移後，就是每個位置該壓低多少 dB。這個增益用在原始錄音上：原取樣率、每個聲道、保留該聲道原來的相位。12 kHz 以上沿用 11–12 kHz 的增益。

長錄音沒問題，只有你指定時段周圍那幾張 8.2 秒的圖會傳給模型。處理一小時的立體聲，扣掉模型的時間不到一分鐘，占 3.5 GB 記憶體。

直接把改好的圖轉回聲音也行得通，但那樣整段錄音就都是合成的了。

`uv run tests/test_offline.py` 不呼叫模型，就能檢查以上所有環節。

## 致謝

- 想法來自 [rikard_io](https://x.com/rikard_io/status/2130413584966365362)：「能用 Nano Banana 3 編輯音訊嗎？能！應該這麼做嗎？大概不應該。」
- 演講錄音屬於[公有領域](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)（甘迺迪總統圖書館）。提示音是 Qvantor 的 [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)，CC0，為做這個例子混進去的。
- 本專案與 Google 沒有隸屬關係。[MIT 授權條款](../LICENSE)。
