# passenger_wsgi.py
# Passenger（cPanel等の共有ホスティングでよく使われるPythonアプリ実行の仕組み）用の入口。
# サーバーがPassengerを使っている場合、このファイルがあるとアクセス時にアプリが起動する。
import sys
import os

# このファイルのあるディレクトリをパスに追加（同じ場所の app.py を読めるように）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Flaskアプリを Passenger が期待する `application` という名前で公開
from app import app as application
