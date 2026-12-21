# 第8回 解答

## 演習

- **STEP 1〜3 の判定（合格／不合格）**：
  - **STEP 1 (`step1-baseline`, run `ba81f0d7`)**: **合格（exit code `0`）**。段階0は `28 passed, 1 warning in 4.93s`、段階1は 3 件すべて合格（`pass_rate: 1.00`, `citation_rate: 1.00`, `search_error_rate: 0.00`, `requests_per_question: 2.33`, 応答時間 平均 `7.16` 秒・中央値 `6.97` 秒・最大 `8.21` 秒、`input_tokens: 10,485`, `output_tokens: 556`, `cost_usd: 0.004536`）。
  - **STEP 2 (`no-citation`, run `5b858b35`)**: **不合格（exit code `1`）**。`app/agent.py` の `INSTRUCTIONS` から出典指示の 1 行のみを削除して実行したところ、`uv run pytest -q`（偽モデル `TestModel` を使用）および段階0は `28 passed` で通過したが、段階1で 3 件すべてが `出典 ✗`・`根拠の回 ✗`（`検索 ✓`・`検索エラーなし ✓`）となり停止した（`pass_rate: 0.00`, `citation_rate: 0.00`, `requests_per_question: 2.33`, 応答時間 平均 `3.95` 秒・中央値 `3.68` 秒・最大 `5.17` 秒）。
  - **STEP 3 (`reverted`, run `7c5fc70f`)**: **合格（exit code `0`）**。`git restore app/agent.py` で差分がゼロになったことを確認後、再実行して全件合格に戻った（`instructions_sha: b922c00126d0`, `pass_rate: 1.00`, `citation_rate: 1.00`, 応答時間 平均 `4.25` 秒・中央値 `4.20` 秒・最大 `5.02` 秒、`input_tokens: 10,568`, `output_tokens: 591`, `cost_usd: 0.004648`）。
  - *補足（Windows CRLF 差分）*：`data/eval/lec08_regression.jsonl` はローカルで CRLF 改行のため、`eval_set_sha` が `ce592f0082d8`（LF 正規化時はベースラインと一致する `c30b872a05e2`）と計算され、全 run の段階0で `物差し（評価セット）` が差分として表示された。`model`, `instructions_sha`, `tools_sha`, `index_sha` はベースラインと一致している。

- **STEP 2 で不合格になった原因（run の比較とトレースから分かったこと）**：
  - `step1-baseline` と `no-citation` の条件（Parameters）を比較すると、中身に関わる差は `instructions_sha` のみだった（`b922c00126d0` → `f5b3ae3f5037`）。`model` (`gemini-3.5-flash-lite`), `tools_sha` (`a56c8c139d05`), `index_sha` (`600d7a3633d8`), `eval_set_sha` (`ce592f0082d8`) はすべて同一（未コミット変更フラグ `git_dirty` のみ `False` → `True`）。
  - MLflow トレース（各 run 3 件）の `search_materials` span を確認すると、どちらの run でも `"lecture"` と `"page"` を含む検索結果が正常に返っていた（例：`lec03-loop` で `{"page_id": "lec03-main-p012", "lecture": 3, "page": 12, ...}`、検索取得ページも `lec01-5steps: [[1,32],[1,34],[1,51],[1,53],[1,54]]` など）。
  - したがって原因は検索側ではなく、**回答側の指示文（出典の指示 1 行を削除したこと）**であると切り分けられた。

- **気づき・疑問**：
  - 通常のユニットテスト（`TestModel`）は固定応答のため指示削除による品質低下を検出できない。段階0（安いテスト＋指紋比較）と段階1（実 LLM＋ルール判定）を分離する 2 段階ゲートが有効に機能した。
  - Windows 環境（`core.autocrlf=true`）では、バイト列をそのままハッシュ化する `eval_set_sha` が改行コードで変わるため、CI（Linux）とローカルで指紋をそろえるなら `.gitattributes` で LF に固定するか、ハッシュ前に改行を正規化するのが望ましい。

---

## 宿題

- **取り組んだレベル**：**基礎（8-1）／実装（8-2）／発展（8-3）すべて**

### 8-1 基礎（予備モデル `gemini-3.1-flash-lite` での比較）

- **やったこと**：コードを変更せず、`AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model` を実行し（run `aaf7f771`）、ベースライン（`data/eval/lec08_baseline.json`）および STEP 1 run（`step1-baseline`, `ba81f0d7`）と比較した。
- **結果**：段階0で `ベースラインから変わったもの: モデル、物差し（評価セット）` と表示され（モデル変更を検出）、段階1は **9 件中 8 件合格・1 件不合格（exit code `1`）** だった。3 回目の `lec03-loop` では HTTP 429 レート制限に 2 回達し、30 秒待機して自動再実行後に合格した。

| 項目 | ベースライン（3回） | STEP 1（`gemini-3.5-flash-lite`, 1回） | 8-1 予備モデル（`gemini-3.1-flash-lite`, 3回） |
|---|---:|---:|---:|
| `model_version` | `gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` |
| `pass_rate` | `1.00 ± 0.00` | `1.00` | **`0.89 ± 0.19`** (8/9) |
| `citation_rate` | `1.00 ± 0.00` | `1.00` | **`0.89 ± 0.19`** (8/9) |
| `search_error_rate` | `0.00` | `0.00` | `0.00` |
| `requests_per_question` | `2.33` | `2.33` | `2.00` |
| `searches_per_question` | `1.33` | `1.33` | `1.00` |
| `latency_sec`（平均） | `2.59 s` | `7.16 s` | **`3.02 s`** |
| `latency_sec_median`（中央値） | — | `6.97 s` | **`2.95 s`** |
| `latency_sec_max`（最大） | — | `8.21 s` | **`3.94 s`** |
| `input_tokens`（合計） | `31,980` (9件) | `10,485` (3件) | `22,199` (9件, -30.6%) |
| `output_tokens`（合計） | `1,864` (9件) | `556` (3件) | `2,306` (9件, +23.7%) |
| `cost_usd`（合計） | `$0.014254` (9件) | `$0.004536` (3件) | `$0.009009` (9件, -36.8%) |

- **障害時の切り替え先としての判断**：**条件付きで「使用可」（常用モデルの代替には不適）**。
  - **理由（長所）**：別モデルのレート制限枠として利用でき、速度が安定して速い（平均 `3.02` 秒・中央値 `2.95` 秒・最大 `3.94` 秒で極端な遅延スパイクがなく、今回の `step1-baseline` 平均 `7.16` 秒より高速）、コストも `-36.8%`（`$0.009009` vs `$0.014254`）と安い。検索エラーは `0.00`。
  - **理由（注意点・短所）**：不合格となった 1 回目 `lec03-loop` の回答末尾を確認すると、`（第3回・p.20）`・`（第3回・p.21）` と検索済みページを正しく参照していたが、**`PDF` という表記が欠落していたため正規表現ルールで不合格**となった。厳密な書式遵守率がやや落ちる（`0.89 ± 0.19`）ほか、全件で検索回数が `1.00` 回（ベースライン `1.33` 回）に減っており、複数回の資料をまたぐ質問での取りこぼし懸念がある。また 9 件連続実行時に 429 が 2 回発生したため、障害時は待機リトライや書式の許容（または案内文の明示）を併用して使うべきと判断した。

### 8-2 実装（出典ページが検索結果に含まれるかを確認するルール追加）

- **やったこと**：
  - `app/gate.py` に `CITATION_PAGES` 正規表現と `extract_cited_pages()` を追加し、単一・複数ページ表記（`第2回・PDF p.52`、`第2回 PDF p.51, p.52`、`第2回・PDF p.51、p.52`、`p.51, 52`）および複数回にまたがる出典から `(回, ページ)` の集合を抽出するようにした。
  - `check_answer()` の戻り値に `"cited_pages_retrieved": bool(cited_pages) and cited_pages.issubset(retrieved)` を追加し、`CHECK_NAMES` に `"cited_pages_retrieved": "出典のページ"` を追加した。
  - `tests/test_gate.py` に `test_cited_pages_retrieved_rule()`（単一一致・未取得 `p.99`・複数ページ・後ろの本文の数字誤認防止・複数回の組照合・出典なし）を追加した。
- **結果**：
  - 指定コマンド確認：
    - `p.52`（取得集合 `{(2, 52)}`）：`{'citation': True, 'searched': True, 'no_search_error': True, 'expected_lecture': True, 'cited_pages_retrieved': True}`
    - `p.99`（取得集合 `{(2, 52)}`）：`{'citation': True, 'searched': True, 'no_search_error': True, 'expected_lecture': True, 'cited_pages_retrieved': False}`
  - ゲート実行 `uv run --with mlflow==3.18.0 python -m app.gate --name new-rule`（run `e7ec1a58`）：**合格（exit code `0`）**。段階0は `29 passed, 1 warning in 4.35s`、段階1は 3 件すべてで新ルール `出典のページ ✓` を含む全 5 ルールに合格（`pass_rate: 1.00`, `citation_rate: 1.00`, 応答時間 平均 `3.72` 秒・中央値 `3.52` 秒・最大 `4.56` 秒、`cost_usd: 0.004685`）。
- **気づき**：
  - 出典が 0 件のときに `set().issubset(retrieved)` が `True` にならないよう `bool(cited_pages)` を条件に入れたことで、「出典なし」でも明確に `False` を返せるようになった。
  - 後ろの文章の「5つの項目」のような数字を誤ってページ番号とみなさないよう、ページ列の連結は `,`、`、`、`/` 区切りに限定した。

### 8-3 発展（GitHub Actions による PR 品質ゲート）

- **やったこと**：
  - `lectures/08/gate.yml` をそのまま `.github/workflows/gate.yml` として配置し、PyYAML で構文が有効かつ雛形と完全一致することを確認した（全 5 ステップ：`actions/checkout@v6`、`uv` セットアップ、段階0、段階1、`GEMINI_API_KEY` 未設定時の警告）。
  - 失敗検証用ブランチ `lec08-gate-test` を `lec08` から分岐させ、`app/agent.py` の出典指示 1 行を削除したコミットを作成して、`lec08` と `lec08-gate-test` の両方をリモートへ push できるよう準備した。
- **ゲートを変更者が書き換えられないようにするための対策（調査結果）**：
  - **ブランチ保護ルール（Branch protection rules / Rulesets）**：`main` および `lec08` などの保護ブランチで「PR 必須」「必須ステータスチェックに `品質ゲート` を指定」「承認レビュー必須」「force push・削除禁止」「管理者への適用（Include administrators）」を有効にし、ゲート未通過・直接 push でのバイパスを防ぐ。
  - **`CODEOWNERS`**：`.github/workflows/`、`data/eval/`、`app/gate.py`、`tests/test_gate.py` を所有チーム／メンテナ指定（例：`/.github/workflows/ @owner`）にし、ブランチ保護の「Require review from Code Owners」と組み合わせることで、コード変更者がゲート本体・評価データ・ワークフローを単独で改変・弱体化できないようにする。
- **GitHub 上での実行結果・残り確認事項**：
  - 本環境には `gh` CLI が未インストールのため、以下は GitHub Web UI での実施・確認事項となる：
    1. fork の **Actions** タブでワークフローが有効であることを確認し、**Settings → Secrets and variables → Actions** に `GEMINI_API_KEY` が登録されていることを確認する。
    2. `lec08-gate-test` → `lec08` の PR を自分の fork 内で作成し、**✗**（段階0合格・段階1の出典ルール不合格）になることを確認する。
    3. `lec08-gate-test` で `git revert --no-edit HEAD && git push` を行い、PR のチェックが **✓** に変わることを確認してマージせずに閉じる。
  - ※ローカル環境では、`lec08` の `.github/workflows/gate.yml` 構文検証、段階0、および STEP 2（`exit 1`）〜 STEP 3（`exit 0`）の再現確認まで完了済み。
