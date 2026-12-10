# banana-audio

[English](../README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md)

録音から特定の音だけ（観客の拍手と歓声、チャイム、鳥の声、足音など）を消し、ほかの音は残します。

スペクトログラムは、音を絵として見せるものです。消したい音がその絵の中でどう見えるかを言葉で伝えると、Google の画像モデル Nano Banana 3 が絵の上でそれを消し、編集された絵が元の録音に対するマスクになります。音は一切生成せず、絵を音に戻すこともありません。絵が暗くなったところだけ元の録音の音量を下げ、指定した区間の外は 1 サンプルも変わりません。

![処理前、処理後、取り除かれた音](../examples/check.png)

*ケネディの「We choose to go to the Moon」（1962 年）に入っている拍手と歓声です。元の録音にある音で、後から重ねたものではありません。上：元の録音。中：処理後。下：取り除かれた音。[音声付きで再生](https://cdn.jsdelivr.net/gh/donovanquiche569-stack/banana-audio@23e7aa2/examples/demo.mp4)、または[ダウンロード](../examples/demo.mp4)。*

エージェント用のスキル（Claude Code、Codex、Antigravity など、`SKILL.md` を読むエージェント向け）で、単体のコマンドラインツールとしても使えます。

## 得意なこと、苦手なこと

**1 つの音だけ**を取り除き、ほかの音を残すのが得意です。消したい音が声に重なっているところでは、[声もいくらか失われます](#声はどれだけ失われるか)。声だけを残したいなら、[DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) のような AI 音声ノイズ除去ツールを使ってください。無料で、自分のパソコンで動き、声以外をすべて取り除きます。

スコアは、結果がきれいな元の録音にどれだけ近いかを dB で表します（SI-SDR、高いほど良い）。声に別の音を混ぜ、それを取り除いて測りました。従来型のノイズ除去は ffmpeg の `afftdn` と Python パッケージ `noisereduce` で、いずれも最も良い点が出た設定での値です。DeepFilterNet 3 は初期設定のままです。

| 録音 | 声に重なった音 | 未処理 | banana-audio | 従来型のノイズ除去（最良） | DeepFilterNet 3 |
|---|---|---|---|---|---|
| スタジアム | 声と同じくらい大きい拍手と歓声 | 1.4 | **7.0** | 4.7 | 5.5 |
| スタジアム | チャイム、3 回 | 7.2 | **18.3** | 7.2 | 10.8 |
| ナレーション | ベル | 3.0 | 12.6 | 3.4 | **13.7** |
| ナレーション | 声より 6 dB 大きいベル | −6.0 | 9.3 | −6.0 | **11.7** |
| ナレーション | 鳥の声 | 3.0 | 15.5 | 3.1 | **17.3** |
| ナレーション | 足音 | 3.0 | 11.5 | 7.0 | **17.4** |
| ナレーション | 時計の秒針の音 | 6.0 | 8.6 | 7.0 | **11.6** |
| ナレーション | ホワイトノイズ | 8.0 | 13.0 | 14.0 | **14.5** |

スタジアムの録音（ケネディの演説）には、残しておきたい会場の音があります。DeepFilterNet はそれも取り除くため、言葉の合間の音は −37 dB から −88 dB まで下がります。banana-audio ではそのまま残ります。ナレーションには声のほかに何も入っておらず、こちらではどの行でも DeepFilterNet が上回ります。

拍手と歓声の行は、演説の別の場面の拍手と歓声を、どちらも入っていない 3 か所に重ね、それぞれ 3 回処理した平均です。ほかの行は、それぞれ録音が 1 つだけなので、目安と考えてください。結果は実行ごとにも変わり、差が大きいこともあります。チャイムの点数は 4 回実行した平均で、各回は 18.0 から 19.1 でした。声より大きいベルは 1 回目が 9.3（表の値）、2 回目が 4.1 でした。チャイムのファイルは [`examples/`](../examples) にあります。ナレーションの録音はこのリポジトリに含まれていません。

声の後ろの音楽や他の人の話し声を取り除くこと（音源分離ツールを使ってください）や、音の追加や修復にも向きません。欠けた部分を埋めるよう頼むと、モデルは誰も言っていない言葉を描きました。複数の話者、サイレン、風の音は試していません。

### 声はどれだけ失われるか

消したい音が声に重なっていると、その音を下げるときに声も一緒に削られます。テストで失われた声のエネルギーは次のとおりです（3 dB で半分）。

| 声に重なった音 | 1～4 kHz | 4～12 kHz（高域） |
|---|---|---|
| 鳥の声、足音、時計の秒針の音 | 0.4～1.5 dB | 0.3～2.2 dB |
| チャイム | 0.3～0.6 dB | 1.5～1.6 dB \* |
| ベル | 1.9 dB | 0.6 dB |
| 声より 6 dB 大きいベル | 3.5 dB | 3.2～6.3 dB |
| 声と同じくらい大きい拍手と歓声 | 平均 5.0 dB（3.4～6.8） | 平均 2.5 dB（0.5～4.7） \* |
| ホワイトノイズ | 2.9 dB | 11.1 dB |

\* 5 kHz までの値です。スタジアムの録音では、声がそのあたりまでしかありません。拍手が現代の録音の高域にどう影響するかは試していません。

消したい音が大きいほど、また絵の中で広い範囲を占めるほど、声は多く失われます。1 kHz より下では最大でも 2 dB でした。表の値は処理した区間全体の平均で、子音によっては、はるかに多く失われることがあります。雑音のない声の録音を同じように下げて計算した値で、耳で確かめた人はまだいません。

ナレーションの高域は DeepFilterNet 3 のほうがよく残り、声より大きいベルでの損失は 0.6 dB、ホワイトノイズでは 3.4 dB でした。ノイズを最後まで消し切ることより高域のほうが大事なら、`--hz LOW:HIGH` を付けてください。その範囲の外の周波数には一切手を付けないので、そこにある不要な音も残ります。

## インストール

[ffmpeg](https://ffmpeg.org/)、[uv](https://docs.astral.sh/uv/)（または numpy の入った Python 3.10 以上）、そして課金を有効にした [Gemini API キー](https://aistudio.google.com/apikey)が必要です。Google の画像モデルには無料枠がありません。キーがなくても、[画像を自分で編集する](#画像の送り先)方法で使えます。

```bash
npx skills add donovanquiche569-stack/banana-audio
export GEMINI_API_KEY=...
```

インストーラー（Node.js が必要）が、どのエージェント用に入れるかを尋ねます。プラグインとして入れることもでき、こちらも 1 行で済みます。

```bash
# Claude Code
claude plugin install banana-audio --marketplace donovanquiche569-stack/banana-audio
# Codex
codex plugin marketplace add donovanquiche569-stack/banana-audio && codex plugin add banana-audio@banana-audio
# Antigravity
agy plugin install https://github.com/donovanquiche569-stack/banana-audio
```

あとは「speech.wav から拍手を消して」と頼むだけです。エージェントが絵を見て、音を描写し、消して、結果を確認します。

## コマンドラインで使う

```bash
git clone https://github.com/donovanquiche569-stack/banana-audio
cd banana-audio
A=skills/banana-audio/scripts/banana_audio.py

# 1. 音はどこにあり、どう見えるか
uv run $A look examples/speech_with_crowd.flac
uv run $A look examples/speech_with_crowd.flac --at 3:8

# 2. 消す（箇所ごとに --at を 1 つ）
uv run $A erase examples/speech_with_crowd.flac -o clean.wav --at 0:15.2 \
  --what "a crowd clapping and cheering: a dense, even, fine-grained grey haze, like sandpaper, that fills the picture from the bottom up to about 4.8 kHz, brightest below 1.6 kHz and again around 2.5 kHz. It lies in the gaps between the voice's groups of lines and also behind and between those lines. The hair-thin vertical lines of single claps and the faint short wavy strokes of shouts and whistles belong to it" \
  --keep "a man's voice: a few short groups of bright, clear, evenly stacked lines that bend and slope, from about 0.2 up to 4.3 kHz, with the broad soft-edged vertical bands of its consonants. Where there is no voice, the result is pure black"
```

`clean.wav`、取り除いた音の入った `clean.removed.wav`、そして箇所ごとに BEFORE（処理前）、AFTER（処理後）、REMOVED（取り除いた音）を並べた画像ができます。REMOVED に声が写っていたら、声の一部も削られています。

ツールは自分の結果も点検します。モデルが絵を描き直していたり、同じ絵の 2 回の編集が食い違っていたりすると、その結果を不合格とし、終了ステータス 3 で終わります。同じコマンドをもう一度実行すると、疑わしい編集だけがやり直されます。

消したい音だけが鳴っている区間（文と文の間の長い拍手など）には、`--at` の代わりに `--silence START:END` を使います。その区間はモデルを使わずに無音になり、費用もかかりません。モデルに任せると、そこにはなかった話し声を描いてしまうことがあります。

**すべては描写しだいです。**「鳥の声を消して」だけでは何も変わりませんでしたが（3.0 → 3.1 dB）、鳴き声の線の形と高さを描写すると消えました（→ 15.6 dB。このときは、きれいな録音の絵が手元にあり、それを見ながら描写しました）。よくある音の見え方は [SKILL.md](../skills/banana-audio/SKILL.md) にまとめてあります。描写は英語で書いてください。ここでのテストはすべて英語で行いました。

## 画像の送り先

| 手元にあるもの | 設定 |
|---|---|
| Gemini API キー | `GEMINI_API_KEY` |
| Vertex AI | `GEMINI_API_KEY` に Vertex の API キーを入れ、`GOOGLE_GEMINI_BASE_URL=https://aiplatform.googleapis.com/v1/projects/YOUR_PROJECT/locations/global/publishers/google` も設定 |
| Gemini API 互換のゲートウェイ | `GEMINI_API_KEY` にそのキーを入れ、`GOOGLE_GEMINI_BASE_URL=https://your.gateway` も設定 |
| API なし | 設定は不要です。`--by-hand` を付けると、ツールが画像とプロンプトを書き出して止まります。好きなアプリで画像を編集し、同じコマンドをもう一度実行すると、続きから進みます |

`GOOGLE_API_KEY` が読まれるのは、`GEMINI_API_KEY` が設定されていないときだけです。

- **費用：** 2026 年 12 月の Google の[料金](https://ai.google.dev/gemini-api/docs/pricing)で、画像 1 枚の編集につき約 6 米セントです。1 枚を 2 回編集して平均するので、短い箇所 1 つで約 12 セント、上の例では 24 セントになります。途中で止まっても、編集が済んだ画像は残り、次の実行はそこから続きます。
- **プライバシー：** 1 枚の画像には録音 8.2 秒分が写り、スペクトログラムは聞き取れる言葉に戻せます。外に出せない録音は送らないでください。
- **動作確認：** Linux で、Vertex AI とゲートウェイを通して確認しました。通常の Gemini API については有効なキーが手元になく、Google のサーバーがリクエストの形式を受け付けることまで確認し、残りは模擬サーバーで試しました。
- **他のモデル：** 3 回のチャイムのうち最も難しい箇所（未処理 9.8 dB、Nano Banana 3 で 17 から 19）で、Nano Banana 2.1（`--model gemini-nano-banana-2.1`）を 1 回試したところ 15.0 でした。GPT の画像モデルで編集すると 4.0 でした。絵を描き直してしまい、声の音質を損なったためです。このような絵はツールが不合格にします。

## しくみ

1. 各区間を、8.2 秒、0～12 kHz のグレースケール画像 1 枚以上にします（24 kHz の音声、1024 点 FFT、黒から白まで 80 dB）。
2. Nano Banana 3 が、描写された形を 2 回消します。
3. 編集前後の絵の差を 2 回分平均し、全体の明るさのずれを補正すると、各点を何 dB 下げるかが決まります。このゲインを、元のサンプルレートのまま、各チャンネルの位相を保って元の録音に適用します。12 kHz より上は 11～12 kHz のゲインに従います。

長い録音でも大丈夫です。モデルに送るのは、指定した区間の前後を含む 1 枚 8.2 秒の画像だけです。1 時間のステレオ録音の処理は、モデルの時間を除いて 1 分未満、メモリ使用量は 3.5 GB でした。

編集した絵そのものを音に戻すこともできますが、その場合は録音全体が人工的な音になります。

`uv run tests/test_offline.py` で、モデルを呼ばずにこれらをすべて確認できます。

## クレジット

- アイデアは [rikard_io](https://x.com/rikard_io/status/2130413584966365362) さんの投稿から：「Nano Banana 3 で音声を編集できる？ できる！ やるべき？ たぶん、やめたほうがいい。」
- 演説はパブリックドメインです。[音声](https://commons.wikimedia.org/wiki/File:Jfk_rice_university_we_choose_to_go_to_the_moon.ogg)はジョン・F・ケネディ大統領図書館、デモ動画の[映像](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv)は NASA のものです。チャイムは Qvantor さんの [Celesta Chime Descending](https://freesound.org/people/Qvantor/sounds/879801/)（CC0）で、2 つ目の例のために混ぜたものです。デモ動画のバナナは Google の [Noto Emoji](https://github.com/googlefonts/noto-emoji) です。
- Google とは無関係です。[MIT ライセンス](../LICENSE)。
