# 価格異常検知Bot（ダミー価格版）

通販商品の価格を定期的に確認し、大きな値下がりをLINEへ知らせるPython Botです。現在は**実サイトへアクセスしません**。安全な開発段階として、`DummyPriceFetcher` が返すダミー価格だけを使います。

## 仕組み

- 商品ごとの価格履歴を、`DATABASE_URL` がある場合はSupabase PostgreSQLへ、ない場合はSQLiteへ保存します。
- 直近20件の過去価格の中央値を比較価格にし、`threshold_percent` 以上の値下がりを異常候補にします。
- 通知済みの異常価格帯では重複送信しません。
- 価格が異常範囲を抜けて正常化すると、次の異常で再通知できます。
- 初回観測時は比較対象がないため通知しません。

## ローカル実行

Python 3.12以降を推奨します。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python watch.py
```

テスト用に価格を変えるには、PowerShellで以下のように設定します。

```powershell
$env:DUMMY_PRICE_YEN = "6500"
python watch.py
```

通常価格（初期値: 10,000円）で一度実行して履歴を作成した後、6,500円で実行すると、30%の閾値を超える値下がりとして検知します。

## 商品と閾値

監視対象は [`products.json`](products.json) に置きます。`id`、`name`、`url` は必須です。`threshold_percent` を商品ごとに指定しないと、`default_drop_percent` が使われます。ここに認証情報や個人情報は入れないでください。

## 価格取得元ごとの構成

商品は任意の `source` で取得元を選べます。省略時は後方互換のため `dummy` です。`watch.py` は取得元を直接判断せず、Fetcher Registryへ委譲します。楽天市場などを追加する場合はFetcherクラスを追加・登録するだけで、監視・履歴・LINE通知の処理は変更しません。

```json
{
  "id": "example-amazon-item",
  "name": "Amazon商品（設定例）",
  "url": "https://www.amazon.co.jp/dp/ASIN",
  "source": "amazon",
  "asin": "ASIN",
  "threshold_percent": 30
}
```

### Amazon公式APIの準備

Amazonの旧Product Advertising API 5.0は非推奨となっているため、このプロジェクトは公式の後継である **Creators API** を前提に準備しています。現段階の `AmazonCreatorsApiFetcher` は認証設定を検証するだけで、HTTPリクエスト、商品ページの取得、スクレイピング、CAPTCHAやアクセス制限の回避は一切行いません。

利用を開始するには、対象マーケットプレイスのAmazon Associates登録、Creators APIへの登録、利用資格の充足、API資格情報の生成が必要です。GitHub Secretsには次の値を登録します。

- `AMAZON_CREATORS_API_CREDENTIAL_ID`
- `AMAZON_CREATORS_API_CREDENTIAL_SECRET`
- `AMAZON_PARTNER_TAG`

値そのものをコード、`products.json`、ログ、Issue、コミットへ書かないでください。未設定の場合は、必要な環境変数名と `product.asin` を示す安全なエラーで停止します。公式の利用条件・前提は[Amazon Creators API documentation](https://affiliate-program.amazon.com/creatorsapi/docs/)で確認してください。

### 楽天市場公式API

`source` に `rakuten` を指定すると、楽天市場商品検索API（公式API）で `item_code` を検索し、レスポンスの `itemPrice` を円の整数として監視します。HTMLの取得やスクレイピングは行いません。

```json
{
  "id": "rakuten-example",
  "name": "楽天市場の商品（設定例）",
  "url": "https://item.rakuten.co.jp/shop-name/item-name/",
  "source": "rakuten",
  "item_code": "shop-name:item-name",
  "threshold_percent": 30
}
```

`item_code` は楽天市場の商品ページURLの `https://item.rakuten.co.jp/` より後ろにある `ショップID/商品ID/` を、`ショップID:商品ID` の形式にしたものです。上記の例では `shop-name:item-name` になります。商品コードは商品詳細ページや楽天WebサービスのAPIテストフォームでも照合できます。

楽天デベロッパーズでアプリケーションを登録し、次の値をGitHubリポジトリの **Settings → Secrets and variables → Actions** にRepository secretsとして登録してください。

- `RAKUTEN_APPLICATION_ID`
- `RAKUTEN_ACCESS_KEY`

ローカルでは同名の環境変数として設定します。どちらか、または `item_code` が不足している場合、Botは安全な設定エラーを出してその商品の取得をスキップします。HTTP通信・JSON解析・商品未検出・価格不在・APIのHTTPエラーも、レスポンス本文や認証値を出さずに安全なエラーとして処理します。

楽天Webサービスの利用規約では、楽天APIを使うアプリに公式バッジ等のクレジット表記が必要です。現状のBotはLINEの非公開通知だけで楽天のAPIデータを画面表示しません。将来、Web画面・アプリ画面・公開レポートで楽天APIのデータを表示する場合は、[公式のクレジット表記](https://webservice.rakuten.co.jp/guide/credit)の提供HTMLを変更せずに表示してください。API仕様・利用制限も[楽天市場商品検索APIの公式ドキュメント](https://webservice.rakuten.co.jp/documentation/ichiba-item-search)を確認してください。

### Yahoo!ショッピング公式API

`source` に `yahoo` を指定すると、Yahoo!ショッピング公式の商品検索API v3を呼び出します。`hits[].code` が `item_code` と完全一致する商品だけを採用し、`hits[].price` を円の整数として監視します。一致しない検索結果の価格は使いません。HTML取得やスクレイピングは行いません。

```json
{
  "id": "yahoo-example",
  "name": "Yahoo!ショッピングの商品（設定例）",
  "url": "https://store.shopping.yahoo.co.jp/store-id/item-id.html",
  "source": "yahoo",
  "item_code": "store-id_item-id",
  "threshold_percent": 30
}
```

`item_code` はYahoo!ショッピングの商品検索APIのレスポンスにある `hits[].code`（`seller_managed_item_id`）です。商品ページURLだけから規則的に作れるとは限らないため、Yahoo!ショッピング商品検索APIで対象を検索し、返された `code` を確認してから登録してください。

Yahoo!デベロッパーネットワークでアプリケーションを登録してClient IDを取得し、GitHubリポジトリの **Settings → Secrets and variables → Actions** に次のRepository secretを登録してください。

- `YAHOO_SHOPPING_CLIENT_ID`

ローカルでは同名の環境変数として設定します。Client IDまたは `item_code` がない場合、Botは安全な設定エラーを記録してその商品の処理を続行します。認証エラー（401/403）、利用制限（429）、HTTPエラー、JSONエラー、商品未検出、価格不在も、認証情報・APIレスポンス本文を出さずに安全なエラーとして扱います。

Yahoo!ショッピング商品検索APIの目安である毎秒1クエリを守るため、Fetcherは同一プロセスからの連続リクエストを最低1秒空けます。15分ごとのActions実行でも、商品数が多い場合は実行時間とAPIの利用ルールを確認してください。APIの仕様・利用制限・利用約款は[Yahoo!ショッピング商品検索API v3の公式ドキュメント](https://developer.yahoo.co.jp/webapi/shopping/v3/itemsearch.html)を確認してください。クレジット表記が必要な公開画面やレポートを将来追加する場合は、Yahoo!の最新の利用約款・ガイドラインに従って必要な表記を実装してください。

#### 実商品の手動取得テスト

実際のYahoo!ショッピングAPIを呼ぶ確認は、通常監視とは完全に分離した手動専用処理です。価格履歴の保存、Supabase、LINE通知は行いません。

GitHubでは **Actions → Yahoo Shopping live check → Run workflow** を選び、対象商品の `hits[].code` を `item_code` に入力して実行します。`YAHOO_SHOPPING_CLIENT_ID` がRepository secretに登録されていれば、ログに一致した商品コード・商品名・税込価格（`price_yen`）が出ます。Client IDやレスポンス本文はログに出ません。

ローカル実行では、意図しないAPI呼び出しを防ぐため、次の3つを明示的に設定してください。

```powershell
$env:YAHOO_SHOPPING_CLIENT_ID = "GitHub Secretと同じClient ID"
$env:YAHOO_SHOPPING_TEST_ITEM_CODE = "APIで確認したhits[].code"
$env:YAHOO_SHOPPING_LIVE_CHECK = "1"
python yahoo_live_check.py
```

商品コードが一致しない、認証に失敗する、利用制限に達する、JSONが不正といった場合は、原因分類に使える安全な例外型だけを表示します。API認証情報・レスポンス本文・HTTPヘッダーは表示しません。

#### キーワードでの商品候補検索

商品コードを調べるため、Yahoo!ショッピング公式API v3で商品キーワードを検索する手動専用処理も用意しています。候補は最大5件で、商品名、商品コード（`hits[].code`）、税込価格（`hits[].price`）、商品URLだけを表示します。DB保存、価格履歴、通常監視、Supabase、LINE通知は一切実行しません。

GitHubでは **Actions → Yahoo Shopping keyword search → Run workflow** を選び、`keyword` に検索語を入力して実行します。`YAHOO_SHOPPING_CLIENT_ID` は既存のRepository secretを使います。表示された候補の `item_code` を、実監視する商品の設定へコピーしてください。

ローカル実行では、意図しないAPI呼び出しを防ぐため、次の3つを明示的に設定してください。

```powershell
$env:YAHOO_SHOPPING_CLIENT_ID = "GitHub Secretと同じClient ID"
$env:YAHOO_SHOPPING_SEARCH_KEYWORD = "ワイヤレスイヤホン"
$env:YAHOO_SHOPPING_KEYWORD_SEARCH = "1"
python yahoo_keyword_search.py
```

この検索もFetcher共通の最低1秒のリクエスト間隔を使用し、定期実行は設定していません。エラー時は例外型だけを表示し、Client ID・HTTPヘッダー・レスポンス本文をログに出しません。

#### Yahoo!商品を監視対象へ登録する

Yahoo!商品を `products.json` に登録するには、`yahoo_register_product.py` を使います。これはYahoo公式APIで指定した `item_code` の商品名・現在価格・URLを完全一致で確認してから、既存の `products.json` に追加する手動専用ツールです。DB、Supabase、価格履歴、通常監視、LINE通知は実行しません。

最初にプレビューだけを実行し、商品名・商品コード・現在価格を確認します。

```powershell
$env:YAHOO_SHOPPING_CLIENT_ID = "GitHub Secretと同じClient ID"
$env:YAHOO_SHOPPING_REGISTER_ITEM_CODE = "APIで確認したhits[].code"
$env:YAHOO_SHOPPING_REGISTER = "1"
python yahoo_register_product.py
```

内容が正しいと確認できた場合だけ、`--confirm` を付けて同じコマンドを再実行します。

```powershell
python yahoo_register_product.py --confirm
```

登録される商品は次のような構成で、必ず `enabled: false` です。登録時の現在価格は検証表示のためだけに使い、価格履歴として保存しません。

```json
{
  "id": "yahoo-store-item-xxxxxxxxxx",
  "name": "APIから確認した商品名",
  "url": "https://store.shopping.yahoo.co.jp/store-id/item-id.html",
  "source": "yahoo",
  "item_code": "store-id_item-id",
  "threshold_percent": 30,
  "enabled": false
}
```

同じ `source: "yahoo"` と `item_code` の組み合わせは重複登録できません。設定ファイルの更新は一時ファイルを使って原子的に行うため、書込み失敗時に中途半端なJSONは残しません。

監視を開始するには、登録内容を確認した後で対象商品の `enabled` を `true` に変更し、変更をコミットしてGitHubへ反映します。監視を解除するには同じ値を `false` に戻します。登録を完全に削除したい場合は、該当する商品オブジェクトだけを `products.json` から削除し、JSON形式を保ったままコミットしてください。`enabled` を省略した既存商品は後方互換のため有効として扱われます。

## LINE設定

LINE Messaging APIのPush Messageを使います。次の値はGitHubリポジトリの **Settings → Secrets and variables → Actions** に、Repository secretsとして登録してください。

- `LINE_CHANNEL_ACCESS_TOKEN`
- `LINE_USER_ID`

ローカルでは同名の環境変数として設定します。これらの値を `.env`、コード、`products.json`、コミットメッセージに書かないでください。未設定の場合、Botは価格判定のみを行い、LINE送信はしません。

## GitHub Actions

`.github/workflows/watch.yml` は15分ごとのスケジュール実行と手動実行に対応しています。

- `pull_request` トリガーを定義していないため、信頼できないPR実行でSecretsを渡しません。
- 権限は `contents: read` だけです。
- ヘッダー、トークン、ID、環境変数全体、HTTPレスポンス本文はログに出しません。

### LINE通知のテスト

GitHubの **Actions → Price watch → Run workflow** で、`run_notification_test` を有効にして手動実行します。この手動テスト時だけ、GitHubの実行IDと再実行番号を含む専用ダミー商品を作り、`PRICE_BOT_TEST_SEED_PRICE_YEN=10000` により比較用価格を1件だけ準備します。`DUMMY_PRICE_YEN=6500` を現在価格として扱うため、30%の既定閾値では35%の値下がりとなり、LINE Secretsが設定されていれば通知まで実行されます。

この履歴準備と専用商品は [`demo_seed.py`](demo_seed.py)、[`notification_test.py`](notification_test.py) に分離され、通常の15分ごとの実行では環境変数が渡らないため動作しません。手動テストでは通常商品を監視せず、通常の価格履歴・通知状態も変更しません。実行ごとに別の商品IDを使うため、同じテストを何度実行しても通知経路を検証できます。

### Supabase PostgreSQLによる履歴の永続化

GitHub-hosted runnerのSQLiteファイルは実行後に消えます。継続した履歴比較には、Supabase PostgreSQLの接続URLを `DATABASE_URL` として設定してください。`DATABASE_URL` が未設定なら、従来どおりSQLiteで動作します（GitHub Actionsでは次回実行へは残りません）。

1. [Supabase](https://supabase.com/) でプロジェクトを作成します。
2. プロジェクト画面の **Connect** から、GitHub ActionsのようなIPv4環境でも利用できる **Session pooler** の接続文字列をコピーします。パスワードに `&`、`#`、`?`、空白などが含まれる場合はURLエンコードしてください。
3. GitHubリポジトリの **Settings → Secrets and variables → Actions → New repository secret** で、名前を `DATABASE_URL` として接続文字列を登録します。
4. 次回のActions実行時に、Botが `price_history` と `alert_state` テーブルおよび必要なインデックスを自動作成します。テーブルにはRLSも有効化されます。

接続文字列にはパスワードが含まれます。`DATABASE_URL` はGitHub Secretsとローカルの環境変数だけで渡し、コード、`products.json`、ログ、Issueへ記載しないでください。ローカルで `.env` を使う場合もGit管理せず、絶対にコミットしないでください。接続はSSLを必須にし、接続エラー時もURLやパスワードをログへ出しません。

## テスト

```powershell
pytest -q
```

## 実サイト連携について

実サイト連携は `price_fetcher.py` に新しい取得器として追加します。追加前に、そのサイトの利用規約、robots.txt、公式APIの有無、アクセス頻度・認証要件を確認し、許可された方法だけを使ってください。
