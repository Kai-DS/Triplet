#!/usr/bin/env python3
# CGIでFlaskアプリ(app.py)を動かす入口。
# アクセスURL例: https://gms.gdl.jp/~ka1/Triplet/index.py
import sys
import os
import cgitb
cgitb.enable(display=1)  # 起動エラーをブラウザに表示（動作確認できたら下の display=0 推奨）

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)  # instance/ 作成や .env 読み込みを確実にするため

# .env を確実に読む（cwd に依存しないように明示）
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env"))
except Exception:
    pass

from wsgiref.handlers import CGIHandler
from app import app

# 動作確認中はエラー内容を見えるようにする（安定したら消してOK）
app.config["PROPAGATE_EXCEPTIONS"] = True

CGIHandler().run(app)
