# Triplet

福岡・博多エリア向けの旅行プラン作成アプリ。スポットを選ぶと Gemini API が時間帯付きのプランとおすすめスポットを生成します。

## 技術構成

- **バックエンド**: Flask + Flask-SQLAlchemy
- **AI**: Google Gemini API
- **DB**: SQLite（デフォルト） / `DATABASE_URL` で外部DBに切替可
- **本番サーバー**: gunicorn

## ローカル起動

```bash
pip install -r requirements.txt
cp .env.example .env   # SECRET_KEY と GEMINI_API_KEY を記入
flask --app app init-db
flask --app app import-spots --sample   # サンプルスポット投入
python app.py
```

`http://localhost:5001` で起動します。

## デプロイ

GitHub + Render を想定。詳細は [DEPLOY.md](DEPLOY.md) を参照してください。

## 主な機能

- スポット選択とマップ表示
- AI による旅行プラン自動生成（朝/夕/1日）
- AI チャットでの相談
- プランの保存・パンフレット表示
- ユーザー登録／ログイン
