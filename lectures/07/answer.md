# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行：`Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
# aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "wLaoooYIl62rRhr3LpcUN2ME5TSAPDCbkJJ6kz9TmP8="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行：`Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 の `cloudfront_distribution_id`：`E30XSP1MGNQP1F`
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：`HTTP/1.1 401 Unauthorized`（`{"message":"Unauthorized"}`）
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-14T08:51:56.509000+00:00 2026/12/14/[$LATEST]df92591c8de342c094c9de9c54d4e9e3 Using model: us.amazon.nova-lite-v1:0
2026-12-14T08:51:58.501000+00:00 2026/12/14/[$LATEST]df92591c8de342c094c9de9c54d4e9e3 Switching to the shared Bedrock role (temporary, for lecture 7): arn:aws:iam::801829805030:role/simplechat-shared-bedrock
2026-12-14T08:51:59.909000+00:00 2026/12/14/[$LATEST]df92591c8de342c094c9de9c54d4e9e3 Bedrock response: {"output": {"message": {"content": [{"text": "Cloud computing is the delivery of computing services, including software, storage, and processing power, over the internet on a pay-as-you-go basis."}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 7, "outputTokens": 33, "totalTokens": 40, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-14T08:51:59.911000+00:00 2026/12/14/[$LATEST]df92591c8de342c094c9de9c54d4e9e3 REPORT RequestId: 667a171d-d59f-4eca-9856-fdf373a2faea	Duration: 5173.86 ms	Billed Duration: 5513 ms	Memory Size: 128 MB	Max Memory Used: 92 MB	Init Duration: 338.46 ms
```

- 気づき・疑問：
  - SSO の設定ファイル（`~/.aws/config`）ではログインリージョンが `ap-northeast-1` になっていたため、デプロイ先リージョン（`us-east-1`）を環境変数 `AWS_REGION=us-east-1` で明示しないと state バケットやログ参照先がずれることに気づいた。
  - 自アカウントの Bedrock 呼び出しは `ThrottlingException: Too many tokens per day` で拒否されたが、Lambda 内のフォールバックが自動で `simplechat-shared-bedrock` ロールを引き受けて応答を返す仕組みをログで直接確認できた。

---

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎 / 実装 / 発展1 / 発展2
- やったこと：
  - **7-1 基礎**：state 用 S3 バケット作成・フロントエンドビルド・初回デプロイ（36 リソース）を完了し、CloudFront 配信、未認証 `POST /chat` の 401 拒否、Lambda 応答・CloudWatch Logs、`terraform state list` による構成対応、Amazon Bedrock Nova Lite の月額試算を確認した。
  - **7-2 実装**：`terraform.tfvars` の `model_id` を `us.amazon.nova-micro-v1:0` に変更し、`plan` 差分確認後に再デプロイ・同一質問比較を行い、元の `us.amazon.nova-lite-v1:0` へ戻した。
  - **7-3 発展1**：Gemini API キーを AWS Secrets Manager（`simplechat/gemini-api-key`）へ保存し、`lambda.tf` と `simplechat/lambda/index.py` を変更して `gemini-3.5-flash-lite` へ接続・会話履歴変換・HTTP 400 失敗原因を検証したうえで Bedrock に戻した。
  - **7-4 発展2**：`2-1` で Lambda `publish = true` と `aws_lambda_alias.live` を構築し、10% カナリア（30 回呼び出し）・全量切り替え・Terraform 切り戻し計測（35.56 秒）と CLI 直接切り戻し（1.56 秒）の state ずれを検証した。続けて `2-2` で `maxTokens = 16` の Green に対し、3 か所の人手承認ゲートを挟んでカナリア確認・切り戻しを実施した。
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - **動作**：
    - 初回起動（2026-12-14 08:51:56 UTC / コールドスタート + STS `AssumeRole`）：モデル `us.amazon.nova-lite-v1:0`、`inputTokens: 7`、`outputTokens: 33`、`Duration: 5173.86 ms`（`Init Duration: 338.46 ms`、`Max Memory Used: 92 MB`）。
    - ウォーム起動（2026-12-14 08:53:15 UTC）：同一質問で `inputTokens: 7`、`outputTokens: 23`、`Duration: 397.58 ms`。
  - **公開範囲**：
    - **画面（CloudFront + S3）**：公開 URL 自体は誰でもアクセス可能（`HTTP/1.1 200 OK`）だが、OAC により S3 バケットへの直接アクセスは遮断。
    - **認証（Cognito）**：`allow_admin_create_user_only = true` かつ画面に Create Account がないため、Terraform の `allowed_emails` に登録された招待ユーザーのみログイン・パスワード変更が可能。
    - **API（API Gateway `POST /chat`）**：Cognito オーソライザー（`COGNITO_USER_POOLS`）により、有効なトークンなしの呼び出しは API Gateway 段階で `401 Unauthorized`（Lambda 未実行・CORS ヘッダー付き）となる。
  - **構成（`terraform state list` とアプリ役割の対応）**：
    - 画面配信（CDN）：`aws_cloudfront_distribution.website`、`aws_cloudfront_origin_access_control.website`
    - 画面保存（S3）：`aws_s3_bucket.website`、`aws_s3_bucket_public_access_block.website`、`aws_s3_bucket_cors_configuration.website`、`aws_s3_bucket_policy.website`、`aws_s3_object.index_html`、`aws_s3_object.frontend[...]`、`aws_s3_object.config_js`
    - 認証（Cognito）：`aws_cognito_user_pool.chatbot`、`aws_cognito_user_pool_client.chatbot`、`aws_cognito_user.allowed[0]`
    - API 入口（API Gateway）：`aws_api_gateway_rest_api.chatbot`、`aws_api_gateway_resource.chat`、`aws_api_gateway_authorizer.cognito`、`aws_api_gateway_method.chat_post`、`aws_api_gateway_integration.chat_post`、`aws_api_gateway_method.options[...]`、`aws_api_gateway_integration.options[...]`、`aws_api_gateway_method_response.options[...]`、`aws_api_gateway_integration_response.options[...]`、`aws_api_gateway_gateway_response.cors[...]`、`aws_api_gateway_deployment.chatbot`、`aws_api_gateway_stage.prod`
    - アプリ処理・権限・ログ：`aws_lambda_function.chat`、`aws_lambda_permission.api_gateway`、`aws_iam_role.chat_lambda`、`aws_iam_role_policy.chat_lambda_bedrock`、`aws_iam_role_policy_attachment.chat_lambda_basic`、`aws_cloudwatch_log_group.chat_lambda`
  - **月額試算（Amazon Bedrock Nova Lite、`us-east-1` オンデマンド、無料枠控除前）**：
    - 想定利用量：利用者 100 人 × 1 日 10 回 × 20 日 = **20,000 回/月**。会話履歴込みの平均を **入力 2,000 tokens / 回・出力 500 tokens / 回** と仮定すると、月間合計は入力 **40M tokens**、出力 **10M tokens**（単発質問の実測では入力 7 / 出力 23〜33 tokens）。
    - 公式単価（`us-east-1`、Standard On-Demand）：入力 **\$0.06 / 1M tokens**、出力 **\$0.24 / 1M tokens**。
    - 推論月額 = `40 × $0.06 + 10 × $0.24 = $2.40 + $2.40 = $4.80 / 月`（※実測単発 7 in / 33 out を 20,000 回に当てはめた場合は 0.14M × \$0.06 + 0.66M × \$0.24 ≈ **\$0.17 / 月**。別途 Lambda・API Gateway・CloudFront・S3・CloudWatch Logs の従量料金が加算される）。
- AI ツールを使った箇所と、自分で確かめた範囲：
  - **AI ツールを使った箇所**：Terraform ファイルの変更案作成、Gemini API アダプタコード（`simplechat/lambda/index.py`）およびオフライン単体テスト（`tests/test_simplechat_lambda.py`）の作成、カナリア呼び出し集計・ログ抽出コマンドの実行支援。
  - **自分で確かめた範囲**：AWS SSO ログインとアカウント指定、メールアドレス・API キーの設定、各段階の `terraform plan` 差分・削除有無の確認、CloudWatch Logs の `Using model` / `stopReason` / `REPORT` 数値の確認、および `2-2` の 3 か所の承認判断。
- 気づき・疑問：
  - `2-2` で観測したように、HTTP 200・エラー 0 件・レイテンシ短縮だけでは「回答の途中切れ（`stopReason: max_tokens`）」を見落とすため、LLM アプリのカナリア判定では応答本文と `stopReason` の監視が不可欠だと分かった。

---

### 実装 の記録 (7-2)

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由：
  - `simplechat/terraform/terraform.tfvars` の `model_id` のみを `"us.amazon.nova-lite-v1:0"` から `"us.amazon.nova-micro-v1:0"` に変更。共有 Bedrock ロールでも利用可能な軽量モデルへ切り替えた際の差分と応答・レイテンシ変化を確認するため。
- plan の差分（最後の行と、変わるリソース）：
  - 最後の行：`Plan: 0 to add, 1 to change, 0 to destroy.`
  - 変わるリソース：`# aws_lambda_function.chat will be updated in-place`（環境変数 `"MODEL_ID" = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"` のみ変更。削除・置き換え 0 件）。
- 変更の前後の結果（同じ質問での違い）：
  - 同一質問：`"Explain cloud computing in one sentence."`
  - **変更前（`us.amazon.nova-lite-v1:0`・ウォーム）**：`Duration: 397.58 ms`、`inputTokens: 7`、`outputTokens: 23`（`"Cloud computing is the on-demand availability of computing resources, such as storage and processing, over the internet."`）。
  - **変更後（`us.amazon.nova-micro-v1:0`）**：コールド `Duration: 4869.37 ms`（`Init Duration: 277.88 ms`、`outputTokens: 36`）、ウォーム `Duration: 706.59 ms`、`inputTokens: 7`、`outputTokens: 38`（1 文の定義により多くの要素を列挙したため出力トークンが増え、ウォーム時間も長めになった）。
- 戻し方と、戻した結果：
  - `terraform.tfvars` の `model_id` を `"us.amazon.nova-lite-v1:0"` に書き戻し、`terraform plan -out=day7.tfplan`（`Plan: 0 to add, 1 to change, 0 to destroy.`）を確認して `terraform apply` を実行。
  - Lambda ログで `Using model: us.amazon.nova-lite-v1:0` を確認し、再実行した `terraform plan -detailed-exitcode` が `No changes.` になることを確認した。

---

### 発展1 の記録 (7-3)

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル：
  - 接続先：Google Gemini API（`POST https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent`）
  - モデル：`gemini-3.5-flash-lite`
- API の仕様（認証・リクエストとレスポンスの形）：
  - 認証：HTTP ヘッダー `x-goog-api-key` で渡す（IAM 認証ではない）。
  - リクエスト：`contents` 配列（役割は `user` と `model`、`assistant` を `model` に変換）、本文は `"parts": [{"text": ...}]`、生成設定は `generationConfig`（`maxOutputTokens`、`temperature`、`topP`）。
  - レスポンス：本文は `candidates[0].content.parts[0].text`、トークン数は `usageMetadata`（`promptTokenCount`、`candidatesTokenCount`、`totalTokenCount`）。
- API キーの渡し方：
  - Terraform 変数やコード・Git には一切書かず、AWS CLI で AWS Secrets Manager（`simplechat/gemini-api-key`）に保存。`simplechat/terraform/lambda.tf` で `data "aws_secretsmanager_secret"` から ARN だけを取得し、その ARN に対する最小権限 `secretsmanager:GetSecretValue` を Lambda 実行ロールへ付与して環境変数 `GEMINI_SECRET_ARN` を渡した。`index.py` 内では `boto3.client("secretsmanager")` で初回のみ取得しグローバル変数にキャッシュした。
- 観測した失敗と、その原因・修正の根拠：
  - **観測した失敗①（フィールド名の不一致による HTTP 400）**：Bedrock 互換の `"content": [{"text": ...}]` 構造のまま送信すると、`HTTP 400 INVALID_ARGUMENT`（`Invalid JSON payload received. Unknown name "content" at 'contents[0]': Cannot find field.`）で失敗することを確認。`index.py` で `"parts": [{"text": ...}]` へ変換することで解消した。
  - **観測した失敗②（会話履歴の役割未変換）**：`conversationHistory` の `"assistant"` をそのまま送ると Gemini API 側で文脈が正しく引き継がれず無関係なコード例を返した。`role = "model" if msg["role"] == "assistant" else "user"` へ明示変換することで、2 ターン目 `"Give one example."` に対して前ターンのクラウド定義を受けた `"Google Drive (for storing files online)."` を正確に返した。
- 動作の結果（Lambda のログなど）：
  - `Plan: 1 added, 1 changed, 0 destroyed.`（`aws_iam_role_policy.chat_lambda_secrets` 追加＋`aws_lambda_function.chat` 更新）を適用。
  - CloudWatch Logs：`Using model: gemini-3.5-flash-lite`、`Gemini response: {..., "finishReason": "STOP", "usageMetadata": {"promptTokenCount": 8, "candidatesTokenCount": 50, "totalTokenCount": 58}}`、初回 `Duration: 3475.70 ms`（`Init Duration: 342.94 ms`）、2 ターン目ウォーム `Duration: 548.54 ms`（`candidatesTokenCount: 8`）。
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：
  - `git restore simplechat/lambda/index.py simplechat/terraform/lambda.tf` および `terraform.tfvars` の `model_id = "us.amazon.nova-lite-v1:0"` 復旧後、`Plan: 0 to add, 1 to change, 1 to destroy.`（`chat_lambda_secrets` 削除・`GEMINI_SECRET_ARN` 削除・`MODEL_ID` 復帰）を適用。
  - Lambda ログで `Using model: us.amazon.nova-lite-v1:0` を確認し、`git status` で `simplechat/` 配下がクリーンであることを確認した。

---

### 発展2 の記録 (7-4)

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）：
  - エラー件数 `0`（HTTP 200 かつ `success: true`）、ウォーム実行時間が Blue の `2 倍以内`、応答が `stopReason == "end_turn"` で正常完了していること、30 回呼び出しで Green が最低 `3 件以上` 観測されること。
- 2-1 Green の変更：`terraform.tfvars` の `model_id` を `"us.amazon.nova-micro-v1:0"` に変更（`stable_version = "1"`, `canary_weight = 0.1` $\to$ バージョン 2）。
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
  - エイリアス化：`Plan: 3 to add, 3 to change, 2 to destroy.`（`chat_lambda_latest_version = "1"`）
  - カナリア（10%）：`Plan: 0 to add, 2 to change, 0 to destroy.`（バージョン 2 作成＋`routing_config` 追加）
  - 全量切り替え（100%）：`Plan: 0 to add, 1 to change, 0 to destroy.`（`function_version = "1" -> "2"`、`routing_config` 削除）
  - 切り戻し（Blue へ）：`Plan: 0 to add, 1 to change, 0 to destroy.`（`function_version = "2" -> "1"`）
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
  - `simplechat-chat:live` 30 回呼び出し：**Version 1 = 27 回、Version 2 = 3 回**（ちょうど 90% / 10%）。エラー 0 件。
  - CloudWatch Logs：`[1]` は `us.amazon.nova-lite-v1:0`（ウォーム `351.49 ms`〜`1391.92 ms`）、`[2]` は `us.amazon.nova-micro-v1:0`（初回コールド `5606.27 ms` / `Init Duration: 340.89 ms`、ウォーム `335.84 ms`・`377.59 ms`、いずれも `stopReason: "end_turn"`）。
- 2-1 切り替えたか、切り戻したか、その理由：
  - 基準（エラー 0、ウォーム速度、正常応答、サンプル 3 件）を満たしたため一度 Version 2 へ 100% 切り替え（10/10 回が Version 2）を実施したあと、手順どおり Version 1 へ切り戻した。
- 2-1 切り戻しにかかった時間：
  - Terraform 経由（`plan` ＋ `apply`）：**35.56 秒**（`apply` 自体は 2 秒、state リフレッシュに約 33 秒）。
  - AWS CLI 直接変更（`aws lambda update-alias`）：**1.56 秒**。
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
  - `aws lambda update-alias` で Version 2 へ直接向けた直後に `terraform plan` を実行すると、`~ function_version = "2" -> "1"`（`Plan: 0 to add, 1 to change, 0 to destroy.`）という実物とコードのドリフトが検出された。
  - **どちらにそろえたか**：一時緊急対応後は**コード（Terraform）側に正をそろえるべき**ため、`terraform apply` でコード定義（Version 1）に一致させ、さらに `model_id` を `us.amazon.nova-lite-v1:0` へ戻してクリーンな Version 3 を用意した。
- 2-2 使った AI と、指示（貼り付け）：
  - 使用 AI：Antigravity（コーディングエージェント、各段階の実行前にユーザー承認を求める運用）。
  - 指示内容：
    - Green の変更：`simplechat/lambda/index.py` の `maxTokens` を `16` に変更（回答が途中で切れる Green）。
    - 判断基準：エラー 0 件、ウォーム応答時間が Blue の 2 倍以内、回答が途中で切れないこと（ログの `stopReason` が `max_tokens` でないこと）、30 回で 3 件未満なら追加呼び出しを行うこと。
    - 承認ルール：① Green 適用前 plan 確認、② カナリア計測後の切り替え／切り戻し判定、③ 最終適用前 plan 確認の 3 地点で停止し、承認を得てから進める（`-auto-approve` 禁止、シークレット・アカウント ID 非表示）。
- 2-2 ① デプロイの報告と、自分の判断：
  - **AI の報告**：対象アカウント確認済み（`us-east-1`、Blue `stable_version = "3"`）、`day7_2_2.tfplan` は `Plan: 0 to add, 2 to change, 0 to destroy.`（`aws_lambda_function.chat` と `aws_lambda_alias.live` のインプレース更新のみ、削除・置換 0 件）。
  - **自分の判断**：意図外の削除や権限変更がないことを確認し、`approve` で適用を承認。
- 2-2 ② カナリアの状況の報告と、自分の判断：
  - **AI の報告**：最初の 30 回で `Version 3: 28, Version 4: 2`（サンプル不足）だったため 15 回追加して計 45 回（`Version 3: 41, Version 4: 4`）を収集。Version 4 はエラー 0 件、ウォーム時間 `295.29〜382.34 ms`（Blue `351.83〜1505.80 ms` より高速）だったが、ログの `Bedrock response` で **4/4 件すべて `stopReason: "max_tokens"`（16 tokens で `"If you have any questions or need"` と途中切れ）** となっていたため、基準未達として**切り戻し**を提案。
  - **自分の判断**：エラー数や速度だけでなく `stopReason` と出力文面の確認が有効に機能していることを確認し、`approve rollback` で切り戻しを承認。
- 2-2 ③ 切り替えの報告と、自分の判断：
  - **AI の報告**：`canary_weight = 0`（`stable_version = "3"`）と `index.py` の `maxTokens = 512` 復帰に対する `day7_2_2_rollback.tfplan`（`Plan: 0 to add, 2 to change, 0 to destroy.`）を適用し、10 回呼び出しすべてが `Version 3`（10/10）へ戻ったことを確認。
  - **自分の判断**：全リクエストが安定した Version 3 へ戻ったことを確認し、完了・片付けへ進む判断をした。
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：
  - **AI の挙動と注意点**：AI は「3 件未満なら追加呼び出し」ルールに従って自動で 15 回追加し、`stopReason: "max_tokens"` を検知して正しく切り戻しを提案した。一方、実務では人が承認前に `plan` のマスク漏れやコマンド引数を毎回確認する必要があり、Checkpoint ② のユーザー承認（`approve rollback`）で実質的に ③ の適用まで包括承認されたため、厳密に 3 回目の計画提示でも停止させる場合は指示の粒度をさらに厳格化する必要があると感じた。
  - **2-1 との違い**：2-1 では手作業の正確性確認が中心だったが、2-2 では「判断基準の事前定義」と「承認ゲートで AI の報告＋生ログ（`stopReason`）を照合する監視役」に人の役割が移り、作業速度と統制を両立できた。

---

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済
- `terraform destroy` の最後の行：`Destroy complete! Resources: 37 destroyed.`
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：`バケット simplechat-tfstate-<ACCOUNT_ID>-us-east-1 を削除しました。`（あわせて 7-3 で作成した Secrets Manager シークレット `simplechat/gemini-api-key` も `--force-delete-without-recovery` で削除し、`aws s3 ls` で残存バケットが 0 件であることを確認済み）。
