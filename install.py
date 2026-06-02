#!/usr/bin/env python3
# 足りないライブラリを pip install --user でユーザー領域(~/.local)に入れるCGIスクリプト。
# SSHが使えない環境向け。ブラウザで開くと結果が表示される。
import sys
import os
import cgitb
cgitb.enable(display=1)

print("Content-Type: text/html; charset=utf-8\n")
print("<pre>")

# --- 実行環境の確認 ---
print("=== 実行環境 ===")
print("uid:", os.getuid())
try:
    import getpass
    print("user:", getpass.getuser())
except Exception as e:
    print("user: (取得失敗)", e)
print("home:", os.path.expanduser("~"))
print("python:", sys.executable)
print()

# --- pip があるか ---
import subprocess
print("=== pip の確認 ===")
try:
    r = subprocess.run([sys.executable, "-m", "pip", "--version"],
                       capture_output=True, text=True, timeout=30)
    print(r.stdout.strip() or r.stderr.strip())
except Exception as e:
    print("pip 確認失敗:", e)
print()

# --- 足りないライブラリをインストール（--user でホームに入れる） ---
packages = [
    "Flask-SQLAlchemy==3.1.1",
    "Flask-WTF==1.2.1",
    "python-dotenv==1.0.0",
    "google-generativeai==0.3.2",
]
print("=== pip install --user 実行 ===")
print("対象:", ", ".join(packages))
print("（少し時間がかかります…）")
print()
cmd = [sys.executable, "-m", "pip", "install", "--user", "--no-cache-dir"] + packages
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=280)
    print("RETURN CODE:", r.returncode)
    print("--- STDOUT (末尾) ---")
    print(r.stdout[-4000:])
    print("--- STDERR (末尾) ---")
    print(r.stderr[-4000:])
except subprocess.TimeoutExpired:
    print("⚠️ タイムアウト。もう一度開くと続きから入る場合があります。")
except Exception:
    import traceback
    traceback.print_exc()

print("</pre>")
