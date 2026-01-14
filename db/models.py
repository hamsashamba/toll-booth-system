from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Vehicle(db.Model):
    __tablename__ = "vehicles"

    vehicle_number = db.Column(db.String(20), primary_key=True)
    owner_name = db.Column(db.String(100), nullable=False)
    aadhar_number = db.Column(db.String(12), unique=True, nullable=False)
    dob = db.Column(db.Date, nullable=False)
    vehicle_type = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    toll_card_balance = db.Column(db.Float, default=0.0)
    is_stolen = db.Column(db.Boolean, default=False)


class Admin(db.Model):
    __tablename__ = "admins"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class TollTransaction(db.Model):
    __tablename__ = "toll_transactions"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(db.String(20), db.ForeignKey("vehicles.vehicle_number"))
    amount = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, server_default=db.func.now())
    status = db.Column(db.String(20), nullable=False)  # "deducted", "insufficient", "stolen"
