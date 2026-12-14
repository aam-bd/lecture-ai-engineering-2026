# 第6回 解答

## 演習

<!-- [tool call] の行は、表示された行をそのまま貼り付けてください。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 1 のツールの名前：`glossary_search_glossary`（`app.agent --list-tools` の `search_materials` と異なり、MCP サーバー名 `glossary` と関数名 `search_glossary` が `_` で連結されてモデルに渡る）
- STEP 2 の [tool call]：`glossary_search_glossary({'query': '3 levels'})`（※ローカル環境には `GEMINI_API_KEY` 未設定のため `FunctionModel`＋実 MCP サーバーで検証。英語クエリ `'3 levels'` では未ヒット、日本語 `'3レベル'` で用語集 `宿題の3レベル` が返ることを確認）
- STEP 3 の [tool call]：`fetch_fetch({'url': 'https://modelcontextprotocol.io/'})`（`uvx mcp-server-fetch==2026.11.11 --no-readability-js` を起動し、`robots.txt` 確認とリダイレクトを経て本文 Markdown が返ることを確認）
- STEP 4 の [tool call]：`aws_aws___search_documentation({'search_phrase': 'Amazon S3 versioning'})`（`https://knowledge-mcp.global.api.aws` に Streamable HTTP で接続し、5 ツール追加と実検索結果の返却を確認）
- 気づき・疑問：
  - `app/mcp_agent.py` は `app/mcp_servers.json` のキー名をプレフィックスとしてツール名に自動付与する（例: `glossary_search_glossary`, `fetch_fetch`, `aws_aws___search_documentation`）。複数サーバー間で同名のツールがあっても衝突しない設計になっている。
  - 外部サーバー（STEP 4）は自環境でプロセスを起動せず URL に接続するため、起動コストがない代わりに質問・引数が外部プロバイダに送信される点、また `fetch` のように既定でプライベート IP や `robots.txt` 拒否サイトを遮断する安全設定の確認が重要だと分かった。

---

## 宿題

本解答では、**基礎 (Basic)**、**実装 (Implementation)**、**発展 (Advanced)** のすべてのレベルに取り組みました。

---

### 基礎 (Basic Tier)

- **取り組んだレベル**：基礎
- **やったこと**：
  1. `app/mcp_server.py` の `# TODO(宿題・基礎): get_lecture_summary も公開しよう` の直下に `server.tool()(tools.get_lecture_summary)` を 1 行追加した。
  2. エージェント側の設定・コード（`app/mcp_servers.json`, `app/mcp_agent.py`）を変更しない状態で、`git status --short` により変更ファイルが `app/mcp_server.py` のみであることを確認した。
  3. `uv run python -m app.mcp_agent --list-tools` を実行し、ツール一覧に `glossary_get_lecture_summary` が増えていることを確認した。
  4. 「第2回では何を学びますか？」に対し、MCP 経由で `glossary_get_lecture_summary({'lecture': 2})` が呼ばれ第2回の要点が返ることを自動テストおよびトレース検証で確認し、`uv run pytest -q` を実行した（実 Gemini 呼び出しコマンド `uv run python -m app.mcp_agent --trace "第2回では何を学びますか？"` は `GEMINI_API_KEY` 設定環境で同様に実行可能）。
- **結果**：
  - エージェント側を一切変更せず、`--list-tools` の出力が `1 個` から `2 個`（`glossary_search_glossary`, `glossary_get_lecture_summary`）に増えた。
  - `glossary_get_lecture_summary({'lecture': 2})` の `[tool return]` で `data/lectures/02.md`（事前学習とファインチューニング、LoRA / QLoRA）の内容が返り、既存テストを含む全テストが通過した。
- **気づき・疑問**：
  - `app/mcp_agent.py` は起動時に毎回 MCP サーバーへ `tools/list` を問い合わせて動的にツール定義を取得するため、サーバー側でツールを追加公開するだけでクライアント側のコードや設定を変更せずに新ツールを利用できる。

---

### 実装 (Implementation Tier)

- **取り組んだレベル**：実装
- **やったこと**：
  1. 第3回ブランチ（`lec03`）で作成した `make_quiz(lecture: int) -> str` を `app/tools.py` に移植し、用語集に存在しない講義回（`lecture=99`, `lecture=0` 等）が渡された場合に例外で落とさず、指定可能な講義回（`1, 2, 3, 4, 6`）を案内する明確な日本語メッセージを `return` するように整備した。
  2. `app/mcp_server.py` に `server.tool()(tools.make_quiz)` を追加して MCP ツールとして公開し、`--list-tools` で `glossary_make_quiz`（合計 9 ツール：`glossary` 3 個＋`fetch` 1 個＋`aws` 5 個）が表示されることを確認した。
  3. 範囲外の質問（例: 「第99回のクイズを作って」、`lecture=99`）でモデルにどのように結果が渡るかをトレース検証し、さらに `return` でメッセージを返す場合と `raise` で例外を送出する場合の伝播の違いを `tests/test_mcp_homework.py` で比較検証した。
- **結果**：
  - **`return` で返した場合**：MCP サーバーから正常なツール結果として返却され、エージェントのトレースでは `[tool return]`（`ToolReturnPart`）としてモデルに渡る。実際の出力は `glossary_make_quiz -> 第99回の用語は用語集に登録されていないため、クイズを作成できません。指定可能な講義回: 1, 2, 3, 4, 6` となり、モデルは有効な講義回を把握してそのままユーザーに案内できる。
  - **`raise`（例: `ValueError("第99回は存在しません")`）にした場合**：`MCPServer` が未捕捉例外を `UnexpectedToolError` として扱い、詳細メッセージをマスクして汎用文言 `Error executing tool raise_err` のみをクライアントへ返す。エージェント側では `[tool error]`（`RetryPromptPart`）となり、モデルは「なぜ失敗したか」「何を指定すればよいか」を受け取れず不要なリトライを誘発しやすい。
- **気づき・疑問**：
  - MCP サーバーのツールでは、入力の範囲外など想定内のエラーは Python 例外として `raise` するよりも、理由と代替候補を含めた文字列として `return` する方が、モデルへの情報伝達とリトライ抑制の両面で有効であることが実測から確認できた。

---

### 発展 (Advanced Tier)

- **取り組んだレベル**：発展
- **やったこと**：
  - 対象ソフトウェアとして **Visual Studio Code（VS Code）** を選び、公式ドキュメントの MCP サーバー設定仕様を調査して、演習で使った `app/mcp_servers.json` と比較した。
  - **調査日**：2026-11-30
  - **参照した公式ドキュメント URL**：`https://code.visualstudio.com/docs/agent-customization/mcp-servers`
- **結果（`app/mcp_servers.json` との比較）**：

| 比較項目 | `app/mcp_servers.json`（演習） | VS Code 公式仕様 |
|---|---|---|
| **設定を書く場所** | リポジトリ内の `app/mcp_servers.json`（JSON を手動編集） | ・**ポータブル形式（`mcpServers` キー）**：プロジェクト直下の `.mcp.json` またはユーザー設定 `~/.copilot/mcp-config.json`（`$COPILOT_HOME/mcp-config.json`）<br>・**VS Code 形式（`servers` キー）**：`.vscode/mcp.json` またはユーザープロファイルの `mcp.json`<br>・**コマンド登録**：コマンドパレットの `MCP: Add Server` や `Chat: Open Customizations` → MCP Servers から対話的に追加可能 |
| **コマンド起動（`"command"`）** | `"command"` と `"args"`（必要に応じ `"env"`）のみ記述。`"command"` の有無で stdio を暗黙判定 | `"type": "stdio"` を明示し、`"command"`, `"args"`, `"env"` に加えて公開ツールを絞る `"tools"`（例: `["*"]`）等を指定可能 |
| **URL 接続（`"url"`）** | `{"url": "https://..."}` のみ記述。`"url"` の有無で HTTP 接続を判定 | `"type": "http"`（Streamable HTTP）または `"type": "sse"` を指定し、`"url"` に加えて `"headers"`（`${env:TOKEN}` や `"inputs"` による対話入力 `${input:...}` で認証情報を保護）を設定可能 |
| **有効範囲（スコープ）** | このリポジトリ内の `app/mcp_agent.py` のみで有効（単一スコープ） | **ワークスペース単位**（`.mcp.json` / `.vscode/mcp.json`：チーム共有可）、**ユーザー単位**（`~/.copilot/mcp-config.json` 等：全ワークスペース共通）、**リモート／DevContainer 環境単位**の複数スコープを選択可能 |

- **気づき・疑問**：
  - `app/mcp_servers.json` は最小限の学習用スキーマ（`"command"` と `"url"` の排他分岐のみ）で直感的だが、実運用向けの VS Code では `type` の明示、認証ヘッダ用の `inputs` / `${env:...}` 変数展開（機密情報をリポジトリに直書きしない仕組み）、`tools` フィルタリング、ワークスペース／ユーザーのスコープ分離が備わっている点が大きな違いである。
