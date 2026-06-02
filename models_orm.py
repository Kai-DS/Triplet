# models_orm.py
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    plans = db.relationship("Plan", backref="user", cascade="all, delete-orphan")

class Spot(db.Model):
    __tablename__ = "spots"
    id = db.Column(db.Integer, primary_key=True)
    osm_id = db.Column(db.BigInteger, unique=True, nullable=True)
    name = db.Column(db.String(100), nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    address = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    plan_spots = db.relationship("PlanSpot", backref="spot", cascade="all, delete-orphan")

class Plan(db.Model):
    __tablename__ = "plans"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    departure = db.Column(db.String(100), nullable=True)
    duration = db.Column(db.String(50), nullable=True)
    generated_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    plan_spots = db.relationship("PlanSpot", backref="plan", cascade="all, delete-orphan")

class PlanSpot(db.Model):
    __tablename__ = "plan_spots"
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey("spots.id", ondelete="CASCADE"), nullable=False)
    order = db.Column(db.Integer, nullable=False)
