# MCS4-Twin

**251 バイト：卓上計算機まるごと一台。31 バイト：平方根。**

[![1971 年のビジコン疑似コード 282 バイトすべてを役割で色分け。2 の平方根の道筋が 1 バイトずつ光る](assets/dna.gif)](https://artkeller.github.io/MCS4-Twin/?lang=ja)

▶ **[1 ステップずつ動くところを見る](https://artkeller.github.io/MCS4-Twin/demo.html?lang=ja)** – インストール不要 · ⚡ **[ESP32 タッチボードに書き込む](https://artkeller.github.io/MCS4-Twin/demo.html?lang=ja#flash)** – ブラウザから · ★ 気に入ったらスターを

これは 1971 年のビジコン 141-PF、Intel 4004 が作られるきっかけとなった計算機の遺伝子です。ビジコンは電卓を 282 バイトの疑似コードとして書き、4004 はそれを解釈するだけです。4004 は馬でした。私たちは 4004 のデジタルツイン MCS4-Twin を作る途中でこのコードを見つけ、取り出し、拡大鏡で調べ、新しく育てました。変更なし、4004 なしで、JavaScript でも ESP32 上の C++ でも Python でも、9,100 個の疑似命令それぞれの前で 4004 と同じ状態です。詳細（英語）：[docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md#busicoms-pseudo-code-without-the-4004)。土台にした先行研究：2009 年の注釈付きリスティング（[4004.com](https://www.4004.com/2009/Busicom-141PF-Calculator_asm_rel-1-0-1.txt)）と The Chip Letter「[Bytecode and the Busicom](https://thechipletter.substack.com/p/bytecode-and-the-busicom)」（2022）。

![MCS4-Twin のラボ：CALC7 が 12345678 ÷ 1000000 × 1000000 を計算](assets/lab.gif)

4004/4040 システムを 3 つの形で：オリジナルのアセンブラコード、Python のデジタルツイン、そして ESP32 と ESP8266 向けの C++ コア。3 つとも同じ ROM イメージを実行します。

**新着：Busicom 141-PF がふたたび印字します。** 4004 はこの印字式電卓のために作られ、1971 年のプログラムが残っています。ツインはそれを変更せずにボードのモデル上で実行します。スイッチ付きキーボード、18 本のハンマーと赤リボンの印字ドラム、ランプを備え、ブラウザの `/141pf` と ESP32-S3 タッチボードで動きます。紙テープは元の取扱説明書の計算例と 1 行ずつ一致します。詳細（英語）：[docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md)。

潜って見つけたこと――13の短い物語。それぞれ「測定」「推定」「未解決」を明記(英語):[docs/FINDINGS.md](docs/FINDINGS.md)。

| ツイン（`/141pf`） | ESP32-S3 タッチボード |
|---|---|
| <img src="docs/images/twin_141pf.png" width="520" alt="ツインの 141-PF ページ"> | <img src="docs/images/touch_141pf.png" width="240" alt="タッチボード上の 141-PF"> |

**タッチ版**（Waveshare ESP32-S3-Touch-LCD-2.8B）：CALC8、CALC8S、CALC7、関数電卓（RPN）CALC7-10E、Busicom 141-PF をオリジナルの 740 kHz で。1971 年のデータシート風スタート画面、2 本指ズーム、減光とスリープ（約 0 mA）、横向きで 4004 の負荷表示。ハンマーが打つたびにブザーが鳴ります。手順（英語）：[docs/ESP32_S3_TOUCH_28B.md](docs/ESP32_S3_TOUCH_28B.md)。

<img src="docs/images/touch_splash.png" width="200" alt="タッチ版のスタート画面"> <img src="docs/images/touch_calc8.png" width="200" alt="タッチ版の CALC8"> <img src="docs/images/touch_landscape.png" width="267" alt="横向き：4004 の負荷">

バージョン **P1V3R34** · Magic `MCS4TWIN-P1V3R34-20261219` · (C) 2026 Thomas Walloschke, secon trust consult · MIT ライセンス · [English](README.md) · [Deutsch](README.de.md)

> リポジトリの言語は英語です。このファイルは概要の日本語版で、内容が異なる場合は `README.md` が優先されます。

**入口：設計スタディ。** 4004 の始まりは日本でした。ビジコンの卓上計算機の注文です。オリジナルの前に、プロジェクトは MCS-4 チップセットによる自前の電卓で機械を説明します。3 幕の設計スタディで、各幕が私たちの書いた 1 つのファームウェアです。

- **CALC8** – 4004、4001 × 3、4002 × 1、4003 × 1、メモリ付き 16 進ドットマトリクス表示器 × 8。1972 年の配線どおり、毎回 8 桁すべてを書き直します。
- **CALC8S** – 同じチップで追加ゲートなし。キー列は ROM 2 のポートから、0 が 4003 を移動し、インバータは不要です。メインループはキーボードだけを走査し、表示はキー入力の後にだけ書き込みます。1972 年には誰も作らなかったであろう思考実験です。
- **CALC7** – 市場向けの解：赤色 7 セグメント 9 桁のマルチプレクス表示、18 キー、4001 × 7、4002 × 2。12 桁の浮動小数点で計算し、8 桁を四捨五入して表示します。`12345678 / 1000000 × 1000000` は `12345678`、`1 / 3 × 3` は `1` になります。

プロジェクトページ：https://artkeller.github.io/MCS4-Twin/ · これを土台とする 4040 の姉妹プロジェクト：[MCS40-Twin](https://github.com/artkeller/MCS40-Twin)

![ラボ（日本語表示）](docs/twin_lab_ja.png)

## クイックスタート

```sh
./build.sh                    # 古いツインを停止、アセンブル、テスト、SBOM 作成、新しいツインを起動
./service.sh status           # 動いている？   (stop, restart, log)
./service.sh install          # ログインのたびに起動するユーザーサービス、sudo 不要
python3 py/twin_calc8.py --keys "12*34="     # スクリプト実行で電卓
```

Windows：`build.cmd`、その後 `service.cmd status|stop|restart|install|uninstall`。

ブラウザで：ランディングページは http://127.0.0.1:4004/landing/?lang=ja、ツインは http://127.0.0.1:4004/?lang=ja です。言語の選択はランディングページとツインで共通です。

必要なのは追加パッケージなしの Python 3.8 以降だけです。C++ との比較には g++ または clang++ が必要です。

## 言語と画面サイズ

英語がリポジトリの言語であり、ツインの既定言語です。ドイツ語と日本語は、ランディングページ、ツインのすべての画面（タブ、ブロック図、データバス、CPU 表示、実行ログ、設計スタディ、歴史、表示器、資料）、および生成される設計スタディ（`docs/DESIGN_STUDY.ja.md`）の代替言語です。日本語の表現について、ネイティブの方からの修正を歓迎します（`CONTRIBUTING.md` 参照）。

画面はウィンドウ幅に合わせて変わります。ラボはウィンドウ幅 1600 px 以上で 3 列、900 px 以上で 2 列（実行ログは下へ）、それ未満で 1 列です。14 インチのノートパソコンから全体を表示できます。

## ボード記述と AI デザイナー

ボードはデータとして記述できます。`boards/` のマニフェストにはファームウェア、チップ、各ポートビットの配線、周辺機器、テストケースが書かれています。アナライザー（`python3 py/mcs4_analyze.py --all`）は、マニフェストとファームウェアの実際の動作を照合します。デザイナー（`py/mcs4_design.py`）は、選んだモデル（Anthropic API 経由の Claude、または Ollama などのローカルモデル）にファームウェアとマニフェストを書かせ、ツインで検証し、合格するまで指摘を返します。詳細（英語）：[docs/BOARD_MANIFEST.md](docs/BOARD_MANIFEST.md)、[docs/DESIGNER.md](docs/DESIGNER.md)。

`esp32/mcs4_twin_serial/` には表示器なしで 3 つの電卓がすべて入っており、シリアルコンソール（115200 baud）で `#8`、`#s`、`#7` により切り替えます。PC 上の模擬クロックで確認済み、実機では未確認です。

## Busicom 141-PF：1971 年のプログラムが自分のマニュアルを印字します

4004 は、表示器を持たない印字式電卓 Busicom 141-PF のために作られました。ツインはそのオリジナルプログラムを変更せずに、周辺ボードのモデル上で実行します。モデルには、小数点・丸めスイッチ付きのキーボード、18 本のハンマーと赤リボンを持つ印字ドラム、3 つのランプが含まれます。紙テープは元の取扱説明書の計算例と 1 行ずつ照合しており、赤字の合計も含めて一致します。

```sh
python3 py/mcs4_141pf.py --dp 2 --round 5/4 "12.3*4.56="
```

ツインには専用ページ `/141pf` があります。元のキーボード図に基づくキーボード、スイッチ、ランプ、1 行ずつ埋まっていく紙テープを表示します。1 % の速度でドラムとハンマーの動きを観察でき、ハンマーが打つたびにクリック音が鳴ります。CALC ボードと同じく、ラボ（ドラム・クロック・ハンマーのロジックアナライザ）、マニフェストから描いたブロック図、4004 とそれが実行する疑似コードインタプリタの 2 つの機械を示す CPU タブ、PC を追うソースもあります。

＋と－は実機と同じく加算機のキーです。`2+3-4+=` は 2 − 3 + 4 を意味します。詳細、出典、既知の相違点（英語）：[docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md)。

## テスト済みの範囲

Python と C++ のコアは、3 つのファームウェアの全テスト（312 回）で同一の状態を出します。CALC8 と CALC8S はそれぞれ 91 件で整数演算と一致し、CALC7 は固定ケース、60 件のランダム計算、20 件の連続計算で Decimal ベースの参照モデルと一致します。負荷メーターは両コアで同じように数え、ファームウェアごとに検証します（キーなしでは負荷ゼロ、キー 1 回につきジョブ 1 件）。Matrix ボタンで16進表示の書体を 5 × 7、4 × 7、HP 1969 に切り替えます（CALC7 を除く）。HP 1969 は HP 初の固体数字表示器 HP 5082-7000 の数字で、Hewlett-Packard Journal 1969年2月号の図2に基づきます（5×7 の枠の輪郭だけが点灯）。この表示器には英字がなく、A–F は同じ様式の独自デザインです。4004 の負荷は電卓タブとラボに表示されます：キーがなければ走査ループ（基線）、キーはループ外のジョブ（スパイク）を起こし、演算ごとの時間（最新と最長）が並びます。ループは各ボード・マニフェストの `idle_loop` で宣言します。141-PF の Python モデルと C++ モデルは、さらに 26 回の実行で同じテープ、ランプ、サイクル、負荷を出します。オリジナルプログラムは 1971 年の説明書の計算例 13 件と既知の癖 6 件を正確に印字します。相違 1 件（40 ÷ 6 が 14 桁ではなく 13 桁）は未解決で、文書化しています。タッチ版は 141-PF を含めボード上で動作し、ユーザーが実機で確認しました。4040 の追加命令の実チップでの動作は未検証です。

## SBOM とセキュリティ

ビルドのたびに、BSI TR-03183-2 の項目を備えた CycloneDX 1.6 の SBOM を `build/sbom/mcs4-twin.cdx.json` に、[CycloneDX Sunshine](https://github.com/CycloneDX/Sunshine) による単体で開ける HTML レポートを `build/sbom/mcs4-twin.sbom.html` に書き出します。詳細と脆弱性の報告方法は [SECURITY.md](SECURITY.md)（英語）にあります。

## 展望：電卓から計測器へ

設計スタディと 141-PF は入口です。4004 の考え方 – 配線ではなくプログラムとしての論理 – が本領を発揮したのは、人が機器を操作する場所、つまり計測器でした。1975 年、John Fluke Mfg. Co. は Intel 4040 を内蔵したシンセサイズド信号発生器 6010A を発表しました。マイクロコンピュータが担ったのはユーザーインターフェースです。Hz・kHz・MHz でのキー入力、自動レンジ、最良の分解能に合わせた数値の位置合わせ、10 件の記憶設定、被試験機器を守るため最大減衰から始まる出力、自動試験システムへの接続。1 年後にはマルチメーター Fluke 8500A が 8080A で動きました。MCS-4 の世界ではこれが展望で、次の幕は 4040（[MCS40-Twin](https://github.com/artkeller/MCS40-Twin)）です。出典：[Microcomputer Digest 第 2 巻第 2 号、1975 年 8 月：Intel 4040 搭載の Fluke 6010A](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf)、[Radiomuseum：8080A 搭載の Fluke 8500A（1976 年）](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html)。

## ライセンスと商標

MIT ライセンス（[LICENSE](LICENSE)）。連絡先：contact@secon-tc.eu。記載のメーカーとは関係のない独立したプロジェクトです。商標については [NOTICE.md](NOTICE.md) を参照してください。第三者のロゴは使用していません。
