# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

録音から特定の音だけ（ベル、チャイム、鳥の声、足音など）を消し、声は残します。

スペクトログラムは、音を絵として見せるものです。消したい音がその絵の中でどう見えるかを言葉で伝えると、Google の画像モデル Nano Banana 3 が絵の上でそれを消し、編集された絵が元の録音に対するマスクになります。音は一切生成せず、絵を音に戻すこともありません。絵が暗くなったところだけ元の録音の音量を下げ、指定した区間の外は 1 サンプルも変わりません。

![処理前、処理後、取り除かれた音](../examples/check.png)

*デモのために、ケネディの「We choose to go to the Moon」（1962 年）にチャイムの音を重ねました。上：処理前。中：処理後。下：取り除かれた音。[音声付きで再生](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@eca3f70/examples/demo.mp4)、または[ダウンロード](../examples/demo.mp4)。*

エージェント用のスキル（Claude Code など、`SKILL.md` を読むエージェント向け）で、単体のコマンドラインツールとしても使えます。

## 得意なこと、苦手なこと

スコアは、結果がきれいな元の録音にどれだけ近いかを dB で表します（SI-SDR、高いほど良い）。声に別の音を混ぜ、それを取り除いて測りました。通常のノイズ除去は ffmpeg の `afftdn` と Python パッケージ `noisereduce` で、いずれも最も良い点が出た設定での値です。

| 声に重なった音 | 未処理 | banana-audio | 通常のノイズ除去（最良） |
|---|---|---|---|
| チャイム、3 回（上の例） | 7.2 | **18.3** | 7.2 |
| ベル | 3.0 | **12.6** | 3.4 |
| 声より 6 dB 大きいベル | −6.0 | **9.3** | −6.0 |
| 鳥の声 | 3.0 | **15.5** | 3.1 |
| 足音 | 3.0 | **11.5** | 7.0 |
| 時計の秒針の音 | 6.0 | **8.6** | 7.0 |
| ホワイトノイズ | 8.0 | 13.0 | **14.0** |

どの行も録音は 1 つだけなので、目安と考えてください。結果は実行ごとにも少し変わります。チャイムの点数は 4 回実行した平均で、各回は 18.0 から 19.1 でした。`examples/` のファイルは 19.1 の回のものです。それ以外の録音はこのリポジトリに含まれていません。

次の用途には向きません。一様なヒスノイズ（ノイズ除去ソフトを使ってください）、声の後ろの音楽や他の人の話し声（音源分離ツールを使ってください）、音の追加や修復です。欠けた部分を埋めるよう頼むと、モデルは誰も言っていない言葉を描きました。人混み、複数の話者、サイレン、風の音は試していません。

## インストール

[ffmpeg](https://ffmpeg.org/)、[uv](https://docs.astral.sh/uv/)（または numpy の入った Python 3.10 以上）、そして課金を有効にした [Gemini API キー](https://aistudio.google.com/apikey)が必要です。Google の画像モデルには無料枠がありません。キーがなくても、[画像を自分で編集する](#画像の送り先)方法で使えます。

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio ~/.claude/skills/banana-audio
export GEMINI_API_KEY=...
```

これは Claude Code のスキル用フォルダです。他のエージェントには、それぞれのスキル用フォルダがあります。あとは「interview.wav からチャイムの音を消して」と頼むだけです。エージェントが絵を見て、音を描写し、消して、結果を確認します。

## コマンドラインで使う

```bash
cd ~/.claude/skills/banana-audio

# 1. 音はどこにあり、どう見えるか
uv run scripts/banana_audio.py look examples/speech_with_chime.flac
uv run scripts/banana_audio.py look examples/speech_with_chime.flac --at 2:3.4

# 2. 消す（箇所ごとに --at を 1 つ）
uv run scripts/banana_audio.py erase examples/speech_with_chime.flac -o clean.wav \
  --at 2:3.4 --at 4.5:5.9 --at 11.2:12.6 \
  --what "a chime of six quick notes: six perfectly level thin bright lines that step down like a staircase from about 2.1 to 0.6 kHz, each starting at a sharp left edge and fading to the right within a second, together with the hair-thin, perfectly straight vertical lines that rise from those starts to the very top of the image, and the grey haze to their right above 4 kHz" \
  --keep "stacks of lines below about 4.5 kHz that bend and curve (the voice) and the even grey grain at the bottom (the hall)"
```

`clean.wav`、取り除いた音の入った `clean.removed.wav`、そして箇所ごとに BEFORE（処理前）、AFTER（処理後）、REMOVED（取り除いた音）を並べた画像ができます。REMOVED に声が写っていたら、声の一部も削られています。

**すべては描写しだいです。**「鳥の声を消して」だけでは何も変わりませんでしたが（3.0 → 3.1 dB）、鳴き声の線の形と高さを描写すると消えました（→ 15.6 dB。このときは、きれいな録音の絵が手元にあり、それを見ながら描写しました）。よくある音の見え方は [SKILL.md](../SKILL.md) にまとめてあります。描写は英語で書いてください。ここでのテストはすべて英語で行いました。

## 画像の送り先

| 手元にあるもの | 設定 |
|---|---|
| Gemini API キー | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` に Vertex の API キーを入れ、`GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` も設定 |
| Gemini API 互換のゲートウェイ | `GEMINI_API_KEY` にそのキーを入れ、`GOOGLE_GEMINI_BASE_URL=https://your.gateway` も設定 |
| API なし | 設定は不要です。`--by-hand` を付けると、ツールが画像とプロンプトを書き出して止まります。好きなアプリで画像を編集し、同じコマンドをもう一度実行すると、続きから進みます |

`GOOGLE_API_KEY` が読まれるのは、`GEMINI_API_KEY` が設定されていないときだけです。

- **費用：** 2026 年 12 月の Google の[料金](https://ai.google.dev/gemini-api/docs/pricing)で、画像 1 枚の編集につき約 6 米セントです。1 枚を 2 回編集して平均するので、短い箇所 1 つで約 12 セントになります。途中で止まっても、終わった画像は残り、次の実行はそこから続きます。
- **プライバシー：** 1 枚の画像には録音 8.2 秒分が写り、スペクトログラムは聞き取れる言葉に戻せます。外に出せない録音は送らないでください。
- **動作確認：** Linux で、Vertex AI とゲートウェイを通して確認しました。通常の Gemini API については有効なキーが手元になく、Google のサーバーがリクエストの形式を受け付けることまで確認し、残りは模擬サーバーで試しました。
- **他のモデル：** 3 回のチャイムのうち最も難しい箇所（未処理 9.8 dB、Nano Banana 3 で 17 から 19）で、Nano Banana 2.1（`--model gemini-nano-banana-2.1`）を 1 回試したところ 15.0 でした。GPT の画像モデルで編集すると 4.0 でした。絵を描き直してしまい、声の音質を損なったためです。そうなったときはツールが警告します。

## しくみ

1. 各区間を、8.2 秒、0～12 kHz のグレースケール画像 1 枚以上にします（24 kHz の音声、1024 点 FFT、黒から白まで 80 dB）。
2. Nano Banana 3 が、描写された形を 2 回消します。
3. 編集前後の絵の差を 2 回分平均し、全体の明るさのずれを補正すると、各点を何 dB 下げるかが決まります。このゲインを、元のサンプルレートのまま、各チャンネルの位相を保って元の録音に適用します。12 kHz より上は 11～12 kHz のゲインに従います。

長い録音でも大丈夫です。モデルに送るのは、指定した区間の前後を含む 1 枚 8.2 秒の画像だけです。1 時間のステレオ録音の処理は、モデルの時間を除いて 1 分未満、メモリ使用量は 3.5 GB でした。

編集した絵そのものを音に戻すこともできますが、その場合は録音全体が人工的な音になります。

`uv run tests/test_offline.py` で、モデルを呼ばずにこれらをすべて確認できます。

## クレジット

- アイデアは [rikard_io](https://x.com/rikard_io/status/2130413584966365362) さんの投稿から：「Nano Banana 3 で音声を編集できる？ できる！ やるべき？ たぶん、やめたほうがいい。」
- 演説は[パブリックドメイン](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)です（ジョン・F・ケネディ大統領図書館）。チャイムは Qvantor さんの [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)（CC0）で、この例のために混ぜたものです。
- Google とは無関係です。[MIT ライセンス](../LICENSE)。
