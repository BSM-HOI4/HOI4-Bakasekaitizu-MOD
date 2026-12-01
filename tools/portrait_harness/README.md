# HOI4 Portrait Harness (`tools/portrait_harness/`)

Bakasekai MOD（`bakasekai/`）および HOI4 向けのポートレート作成ハーネスです。
**Genspark (`@genspark/cli` / `gsk`) 連携** と **ローカル決定論的コンポジット / BSM 減色 (`r104x140_c256_fs`) / QA** を分離した 7 段階パイプラインとして実装しています。

---

## パイプライン構成と処理順（なぜ「切り抜き→カラー化→再マット→背景貼り付け」が基本か）

本ハーネスは 2 通りの順序を切り替え・A/B 比較（`compare-orders`）できます。

### 1. `cutout_first`（デフォルト推奨）
1. `ingest`: EXIF 向き補正、任意トリミング、`bbox-segment`（集合写真からの切り出し）、低解像度ソースの拡大（`fal-ai/recraft-clarity-upscale` / ローカル Lanczos）
2. `cutout`: 白黒元画像から背景切り抜き（`fal-bria-rmbg` / ローカル `border_matte` / `rembg`）→ 境界色デコンタミネーション
3. `stylize`: **ニュートラル・スタジオ単色マット（`#9a9688`）** 上へ人物を配置したうえで、Genspark（`gpt-image-2.5 --tier sunburst` や `nano-banana-2.1`）へ投入し、カラー化＋HOI4 絵画風化。`use_default_style_ref=True` 時は `kido.decoded.png` を画風専用リファレンス（2枚目の `-i`）として添え、顔・服装は 1 枚目を厳守させます
4. `rematte`: カラー化後の毛先・襟の描き変わりを保ったまま `#9a9688` マットを除去（`chroma` 抽出 / `rmbg` / `reuse`）
5. `compose`: 4 倍解像度（`624×840`）で正規の HOI4 背景グラデーション（`kido` / `pavel` 実測値に基づく `hoi4_classic` 等）へフレーミング配置、スタジオ落影・ライトラップ・統一グレーディングを施し、`156×210` へ縮小
6. `export`: `clean` 版（`156×210`）、BSM 本番準拠の `r104x140_c256_fs` 減色版（`bsm`）、`65×67` 傾きフレーム付き顧問アイコン（`small`）を PNG / RGBA32 DDS / TGA で出力し、`.gfx` / `characters` スニペットを生成
7. `qa`: 12 項目の決定論的チェック + Win95 比較シート（`review/stage_strip.png`）+ オフライン HTML ギャラリー（`review/review.html`）

**利点**: AI による色付け時に元の雑多な背景（壁・文字・額縁）の色が肌や服に滲むのを防げます。また再背景貼り付け後も完全な HOI4 統一背景を保証できます。

### 2. `colorize_first`（比較・背景文脈重視用）
`ingest -> stylize -> cutout -> compose -> export -> qa` の順で実行します。
輪郭と元背景の境界が曖昧な極端な低コントラスト写真で、先に AI カラー化してから切り抜いた方が境界分離しやすい場合に有効です。

---

## Genspark (`@genspark/cli`) セットアップ

本ハーネスは公式 npm パッケージ `@genspark/cli`（コマンド名 `gsk`）に対応しています。

```bash
# 1. CLI インストール（未導入の場合）
npm install -g @genspark/cli

# 2. ログイン（ブラウザ認証、またはヘッドレス環境向けに API キー設定）
gsk login
# または: export GSK_API_KEY="gsk_..."

# 3. 環境確認
tools/portrait_harness/hoi4-portrait doctor
```

### 主な利用モデル
| 用途 | モデル名 | 備考 |
|---|---|---|
| カラー化＋HOI4 絵画調（本命） | `gpt-image-2.5` (`--tier sunburst`) | 顔の同一性保持と指示追従性が高い |
| マルチリファレンス画風転写 | `nano-banana-2.1` (`--thinking_level high`) | 画風参照画像と組み合わせやすい |
| 写真寄り忠実カラー化 | `fal-ai/bytedance/seedream/v5/pro` | リアル調のまま着色したい場合 |
| 背景切り抜き | `fal-bria-rmbg` | 髪の毛・襟の切り抜き |
| 集合写真切り出し | `bbox-segment` | `--bbox-prompt "the officer on the left"` 等 |
| 低解像度拡大 | `fal-ai/recraft-clarity-upscale` | 小さい元画像の事前アップスケール |
| VLM 自動検品（任意） | `gsk analyze` | `--vlm-qa` 指定時のみ実行 |

### コスト保護と安全機構
- **`plan` / `--dry-run`**: API を 1 回も叩かず、キャッシュ HIT/MISS と実行予定 `gsk` コマンド、推定有料呼び出し回数を表示します。
- **ステージキャッシュ (`documents/portrait_harness/.cache/`)**: 入力画像＋プロンプト＋モデルの SHA-256 でキャッシュします。背景プリセット（`hoi4_classic` → `kaiserreich`）、フレーミング（`--zoom` / `--headroom`）、減色設定だけを微調整しても Genspark へ再課金されません。
- **終了コード `4` 復旧**: `@genspark/cli` がサーバー生成成功後にローカル保存だけ失敗した場合（終了コード 4）、再生成（二重課金）せず `gsk download` / HTTPS ダウンロードのみで復旧します。

---

## Genspark Web UI とのハイブリッド運用（CLI 課金なし・手動注入）

Genspark のブラウザ版（Web UI）等で切り抜きやカラー化だけ行い、HOI4 背景合成・BSM 減色・`65×67` 顧問アイコン生成・QA だけを本ハーネスに任せることも可能です。

```bash
tools/portrait_harness/hoi4-portrait run \
  --input path/to/source.png \
  --job-id my_leader \
  --tag UTP \
  --backend manual \
  --stylized-file path/to/genspark_web_output.png
```

すでに背景透過済みの画像がある場合は `--cutout-file path/to/cutout.png` を指定できます。

---

## 主な CLI コマンド

```bash
# 環境診断
tools/portrait_harness/hoi4-portrait doctor

# 実行計画（課金なし dry-run）
tools/portrait_harness/hoi4-portrait plan \
  --input path/to/photo.png --job-id leader_01 --tag UTP --backend genspark

# ローカル環境のみで 2 順序を A/B 比較
tools/portrait_harness/hoi4-portrait compare-orders \
  --input path/to/photo_bw.png --job-id test_bw --tag JPN --backend local

# 既存の characters/*.txt から generic ポートレート使用キャラを抽出してバッチ定義生成
tools/portrait_harness/hoi4-portrait init-manifest \
  --characters-file bakasekai/common/characters/UTP.txt --tag UTP \
  --out documents/portrait_harness/utp_batch.json

# バッチ実行（--dry-run あり）
tools/portrait_harness/hoi4-portrait batch \
  --manifest documents/portrait_harness/utp_batch.json --dry-run

# 検証済み出力の MOD 適用とロールバック
tools/portrait_harness/hoi4-portrait apply \
  --run-dir documents/portrait_harness/my_leader \
  --tag UTP --basename UTP_archon_aurelius --variant bsm --ext png --include-small

tools/portrait_harness/hoi4-portrait rollback \
  --apply-manifest documents/portrait_harness/my_leader/apply_manifest.json
```

---

## テスト実行

```bash
/Users/eightman/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  -B -m unittest discover -s tools/portrait_harness/tests -v
```
