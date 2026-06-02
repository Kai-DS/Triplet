#!/usr/bin/env python3
# 診断用CGIスクリプト。サーバーのPython状況と、app.py がなぜ動かないかをブラウザに表示する。
import sys
import os
import cgitb
cgitb.enable(display=1)  # エラーが起きたらトレースバックをブラウザに出す

print("Content-Type: text/html; charset=utf-8\n")
print("<pre>")

print("=== Python ===")
print(sys.version)
print("executable:", sys.executable)
print("cwd:", os.getcwd())
print()

print("=== 必要ライブラリのインストール状況 ===")
for mod in ["flask", "flask_sqlalchemy", "flask_wtf", "wtforms",
            "dotenv", "google.generativeai", "werkzeug", "requests"]:
    try:
        __import__(mod)
        print("OK  ", mod)
    except Exception as e:
        print("NG  ", mod, "->", type(e).__name__, ":", e)
print()

print("=== app.py の読み込みテスト（500の本当の原因） ===")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import app  # noqa
    print("OK: app.py のインポート成功")
except Exception:
    import traceback
    print("NG: app.py のインポートで失敗 ↓")
    traceback.print_exc()

print("</pre>")
