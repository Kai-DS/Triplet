# dataaccess_orm.py
from models_orm import db, User, Spot, Plan, PlanSpot
from werkzeug.security import generate_password_hash

class DataAccess:
    """データベースアクセス用のユーティリティクラス"""
    
    @staticmethod
    def create_user(username, password):
        """新しいユーザーを作成"""
        hashed_password = generate_password_hash(password)
        user = User(username=username, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        return user
    
    @staticmethod
    def get_user_by_username(username):
        """ユーザー名でユーザーを取得"""
        return User.query.filter_by(username=username).first()
    
    @staticmethod
    def get_all_spots(category=None):
        """すべてのスポットを取得（カテゴリでフィルタ可能）"""
        if category:
            return Spot.query.filter_by(category=category).all()
        return Spot.query.all()
    
    @staticmethod
    def get_spot_by_id(spot_id):
        """IDでスポットを取得"""
        return Spot.query.get(spot_id)
    
    @staticmethod
    def create_spot(osm_id, name, lat, lng, category, description=None, image_url=None, address=None):
        """新しいスポットを作成"""
        spot = Spot(
            osm_id=osm_id,
            name=name,
            lat=lat,
            lng=lng,
            category=category,
            description=description,
            image_url=image_url,
            address=address
        )
        db.session.add(spot)
        db.session.commit()
        return spot
    
    @staticmethod
    def create_plan(user_id, title, departure, duration, generated_text, spot_ids):
        """新しいプランを作成"""
        plan = Plan(
            user_id=user_id,
            title=title,
            departure=departure,
            duration=duration,
            generated_text=generated_text
        )
        db.session.add(plan)
        db.session.flush()
        
        # スポットの関連付け
        for idx, spot_id in enumerate(spot_ids):
            plan_spot = PlanSpot(plan_id=plan.id, spot_id=spot_id, order=idx)
            db.session.add(plan_spot)
        
        db.session.commit()
        return plan
    
    @staticmethod
    def get_user_plans(user_id):
        """ユーザーのプラン一覧を取得"""
        return Plan.query.filter_by(user_id=user_id).order_by(Plan.created_at.desc()).all()
    
    @staticmethod
    def get_plan_by_id(plan_id):
        """IDでプランを取得"""
        return Plan.query.get(plan_id)
