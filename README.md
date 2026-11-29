# 価格異常検知Bot（ダミー価格版）

通販商品の価格を定期的に確認し、大きな値下がりをLINEへ知らせるPython Botです。現在は**実サイトへアクセスしません**。安全な開発段階として、`DummyPriceFetcher` が返すダミー価格だけを使います。

## 仕組み

- 商品ごとの価格履歴をSQLiteに保存します。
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

GitHubの **Actions → Price watch → Run workflow** で、`run_notification_test` を有効にして手動実行します。この手動テスト時だけ、`PRICE_BOT_TEST_SEED_PRICE_YEN=10000` により履歴がない商品の比較用価格を1件だけ準備し、`DUMMY_PRICE_YEN=6500` を現在価格として扱います。30%の既定閾値では35%の値下がりとなるため、LINE Secretsが設定されていれば通知まで実行されます。

この履歴準備は [`demo_seed.py`](demo_seed.py) に分離され、通常の15分ごとの実行では環境変数が渡らないため動作しません。既存の価格履歴は上書きしません。

### 重要: GitHub Actions上のSQLite永続化

GitHub-hosted runnerのディスクは実行ごとに破棄されます。このままのワークフローでは、SQLite履歴は**ローカル実行では永続化されますが、Actionsの次回実行には引き継がれません**。定期Botとして本番運用する前に、SQLiteの保存先を無料枠の永続ストレージ（例: 許可された外部DB）へ差し替えるか、履歴を安全に永続化する専用の仕組みを追加してください。秘密情報を利用する外部サービスの接続情報もGitHub Secretsで管理します。

## テスト

```powershell
pytest -q
```

## 実サイト連携について

実サイト連携は `price_fetcher.py` に新しい取得器として追加します。追加前に、そのサイトの利用規約、robots.txt、公式APIの有無、アクセス頻度・認証要件を確認し、許可された方法だけを使ってください。
