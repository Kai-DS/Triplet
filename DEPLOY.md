# デプロイ手順（最小構成）

このアプリは Flask + gunicorn 構成で、Render / Railway / Heroku 系のプラットフォームにそのままデプロイできます。

## 1. 必要な環境変数（プラットフォーム側で設定）

| 変数 | 必須 | 説明 |
|------|------|------|
| `SECRET_KEY` | ✅ | セッション署名用。未設定だと本番起動を停止します。生成例: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `GEMINI_API_KEY` | ✅ | Gemini APIキー |
| `FLASK_DEBUG` | – | 本番では未設定 or `false`（絶対に有効にしない） |
| `DATABASE_URL` | – | 外部DBを使う場合のみ。未設定ならローカルSQLite |
| `PORT` | – | プラットフォームが自動で渡すことが多い |

`.env` は `.gitignore` 済みなのでアップロードされません。値は必ずプラットフォームの環境変数設定画面で登録してください。

## 2. 起動コマンド

`Procfile` に定義済み:

```
web: gunicorn app:app --bind 0.0.0.0:$PORT
```

Render など Procfile を読まないサービスでは、Start Command に同じ内容を設定してください。
Build Command は `pip install -r requirements.txt`。

## 3. データベースについて（重要）

- デフォルトは SQLite（`instance/database.db`）。アプリ起動時にテーブルは自動作成されます。
- ⚠️ **注意**: Render/Railway/Heroku の標準環境はファイルシステムが揮発性で、再起動・再デプロイのたびに SQLite のデータ（保存したプラン・ユーザー）が消えます。
- データを永続化したい場合は、外部DB（PostgreSQL等）を用意して `DATABASE_URL` に設定してください。その際は `requirements.txt` に DB ドライバ（例: `psycopg2-binary`）の追加が必要です。

## 4. 初期データ投入（任意）

スポットデータを入れる場合は、デプロイ後にワンオフコマンドで実行:

```
flask import-spots --sample   # サンプルデータ
flask import-spots            # OpenStreetMapから取得
```

## ローカルでの本番相当の起動確認

```
pip install -r requirements.txt
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
export GEMINI_API_KEY=...
gunicorn app:app --bind 0.0.0.0:5001
```
