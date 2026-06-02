# app.py
import os
import json
import re
import click
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from models_orm import db, User, Spot, Plan, PlanSpot
from forms import SignupForm, LoginForm
from decorators import login_required
# ★ recommend_extra_spots をインポートに追加
from ai_service import generate_plan, chat_with_ai, recommend_extra_spots
from osm_service import import_osm_spots, import_sample_spots

load_dotenv()

# デバッグモードは環境変数で制御（本番では無効にすること）
DEBUG = os.getenv('FLASK_DEBUG', '').lower() in ('1', 'true', 'yes', 'on')

app = Flask(__name__)

# SECRET_KEY は本番では必ず環境変数で設定する（未設定なら起動を止める）
secret_key = os.getenv('SECRET_KEY')
if not secret_key:
    if DEBUG:
        secret_key = 'dev-only-insecure-key'
    else:
        raise RuntimeError(
            'SECRET_KEY が設定されていません。本番環境では環境変数 SECRET_KEY を必ず設定してください。'
        )
app.config['SECRET_KEY'] = secret_key

# DB接続先：環境変数 DATABASE_URL があればそれを優先（無ければローカルSQLite）
# 注意: SQLite はデプロイ先の再起動でファイルが消える場合があります（データ揮発）。
#       永続化が必要なら DATABASE_URL に外部DBを指定してください。
database_url = os.getenv('DATABASE_URL')
if database_url:
    # Render/Heroku 等は 'postgres://' を渡すが SQLAlchemy は 'postgresql://' を要求する
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    instance_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
    os.makedirs(instance_path, exist_ok=True)
    db_path = os.path.join(instance_path, 'database.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# 起動時にテーブルが無ければ作成（初回デプロイ時の手動初期化を不要にする）
with app.app_context():
    db.create_all()

# ==================== ヘルパー関数 ====================
def extract_json_from_text(text):
    if not text: return {}
    try:
        return json.loads(text)
    except:
        pass
    try:
        match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
        if match: return json.loads(match.group(1))
        match = re.search(r'(\{.*\})', text, re.DOTALL)
        if match: return json.loads(match.group(1))
        return {}
    except:
        return {}

# ==================== ページルート ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/map')
def map_page():
    return render_template('map.html')

@app.route('/chat')
def chat():
    return render_template('chat.html')

@app.route('/myplans')
@login_required
def my_plans():
    user_id = session.get('user_id')
    plans = Plan.query.filter_by(user_id=user_id).order_by(Plan.created_at.desc()).all()
    return render_template('myplans.html', plans=plans)

@app.route('/pamphlet/<int:plan_id>')
def pamphlet(plan_id):
    plan = Plan.query.get_or_404(plan_id)

    ai_schedule = []
    ai_recommendations = []

    if plan.generated_text:
        data = extract_json_from_text(plan.generated_text)

        # スケジュール抽出
        if isinstance(data, dict):
            if 'schedule' in data: ai_schedule = data['schedule']
            elif 'plan' in data: ai_schedule = data['plan']
            if 'recommendations' in data: ai_recommendations = data['recommendations']
        elif isinstance(data, list):
            ai_schedule = data

    # ★ AIスケジュールの順番でスポットを並べる
    spots_data = []
    if ai_schedule:
        # AIスケジュールから順番にスポットを取得
        for item in ai_schedule:
            if isinstance(item, dict) and 'spot' in item:
                spot_name = item['spot']
                spot = Spot.query.filter_by(name=spot_name).first()
                if spot:
                    # 重複チェック
                    if not any(s['id'] == spot.id for s in spots_data):
                        spots_data.append({
                            'id': spot.id, 'name': spot.name, 'lat': spot.lat, 'lng': spot.lng,
                            'category': spot.category, 'description': spot.description, 'address': spot.address
                        })
    else:
        # AIスケジュールがない場合は、plan_spotsの順番を使用
        sorted_plan_spots = sorted(plan.plan_spots, key=lambda ps: ps.order)
        spots_data = [{
            'id': ps.spot.id, 'name': ps.spot.name, 'lat': ps.spot.lat, 'lng': ps.spot.lng,
            'category': ps.spot.category, 'description': ps.spot.description, 'address': ps.spot.address
        } for ps in sorted_plan_spots]

    return render_template('pamphlet.html', plan=plan, spots=spots_data,
                         ai_schedule=ai_schedule, ai_recommendations=ai_recommendations)

# ==================== APIルート ====================
# （認証系は省略していますが、変更ありません）

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        user = User(username=form.username.data, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash('アカウントが作成されました。ログインしてください。', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('ログインしました。', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('ユーザー名またはパスワードが正しくありません。', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    flash('ログアウトしました。', 'info')
    return redirect(url_for('index'))

@app.route('/api/spots')
def get_spots():
    spots = Spot.query.all()
    result = [{
        'id': spot.id, 'name': spot.name, 'lat': spot.lat, 'lng': spot.lng,
        'category': spot.category, 'description': spot.description, 'address': spot.address
    } for spot in spots]
    return jsonify(result)

@app.route('/api/generate', methods=['POST'])
def generate_api():
    data = request.json
    spots = data.get('spots', [])
    departure = data.get('departure', '博多駅')
    duration = data.get('duration', '朝から半日')

    # durationの正規化（旧形式からの変換）
    if duration == "半日":
        duration = "朝から半日"

    if not spots: return jsonify({'error': 'スポットが選択されていません'}), 400
    
    try:
        # 1. スケジュール生成
        plan_json_str = generate_plan(spots, departure, duration)
        
        # 2. おすすめスポット生成
        extra_json_str = recommend_extra_spots(spots)
        
        # 3. データをマージする
        plan_data = extract_json_from_text(plan_json_str)
        extra_data = extract_json_from_text(extra_json_str)
        
        if isinstance(plan_data, dict):
            # plan_dataの中にrecommendationsを追加
            plan_data['recommendations'] = extra_data.get('recommendations', [])
            return jsonify(plan_data) # JSONオブジェクトとして返す
        else:
            # 万が一リストで返ってきた場合の保険
            return jsonify({"schedule": plan_data, "recommendations": extra_data.get('recommendations', [])})
            
    except Exception as e:
        print(e)
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat_api():
    data = request.json
    try:
        # データベースから全スポットを取得してAIに渡す
        spots = Spot.query.all()
        spot_list = [{"name": spot.name, "category": spot.category} for spot in spots]

        response = chat_with_ai(
            data.get('message', ''),
            data.get('history', []),
            available_spots=spot_list
        )
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/plans', methods=['POST'])
def save_plan():
    data = request.json
    user_id = session.get('user_id')
    try:
        plan = Plan(
            user_id=user_id,
            title=data.get('title', '無題のプラン'),
            departure=data.get('departure'),
            duration=data.get('duration'),
            generated_text=data.get('generated_text')
        )
        db.session.add(plan)
        db.session.flush()
        spot_ids = data.get('spot_ids', [])
        for idx, spot_id in enumerate(spot_ids):
            db.session.add(PlanSpot(plan_id=plan.id, spot_id=spot_id, order=idx))
        db.session.commit()
        return jsonify({'message': '保存しました', 'plan_id': plan.id})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/plans/<int:plan_id>', methods=['DELETE'])
@login_required
def delete_plan(plan_id):
    plan = Plan.query.get_or_404(plan_id)
    if plan.user_id != session.get('user_id'):
        return jsonify({"error": "権限がありません"}), 403
    db.session.delete(plan)
    db.session.commit()
    return jsonify({"message": "削除しました"})

# CLIコマンド群（省略なし）
@app.cli.command("import-spots")
@click.option('--sample', is_flag=True, help='サンプルデータをインポート')
def import_spots_command(sample):
    if sample:
        count = import_sample_spots()
        click.echo(f"✓ {count}件のサンプルスポットをインポートしました。")
    else:
        click.echo("OpenStreetMapから取得中...")
        count = import_osm_spots()
        click.echo(f"✓ {count}件のスポットをインポートしました。")

@app.cli.command("init-db")
def init_db_command():
    with app.app_context():
        db.create_all()
    click.echo("✓ データベースを初期化しました。")

@app.cli.command("create-admin")
@click.argument('username')
@click.argument('password')
def create_admin_command(username, password):
    with app.app_context():
        hashed = generate_password_hash(password)
        db.session.add(User(username=username, password=hashed))
        db.session.commit()
        click.echo(f"✓ 管理者 {username} を作成しました。")

if __name__ == '__main__':
    # 本番では gunicorn 等のWSGIサーバー経由で `app` を起動する（Procfile参照）。
    # この直接起動は開発用。host/port/debug は環境変数で制御。
    port = int(os.getenv('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=DEBUG)