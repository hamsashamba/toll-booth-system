from flask import Blueprint, render_template, request, redirect, url_for
from db.models import db, Vehicle  # Updated import from db folder

user_bp = Blueprint("user", __name__)

@user_bp.route("/")
def index():
    vehicles = Vehicle.query.all()
    return render_template("index.html", vehicles=vehicles)

@user_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        dob = request.form["dob"]
        aadhar_number = request.form["aadhar_number"]
        vehicle_number = request.form["vehicle_number"].strip().upper()
        vehicle_type = request.form["vehicle_type"]
        email = request.form["email"]
        phone = request.form["phone"]

        # Check if vehicle already exists
        existing_vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number).first()
        if existing_vehicle:
            return render_template("register.html", error="❌ Vehicle with this number already exists!")

        # Create new vehicle entry
        new_vehicle = Vehicle(
            owner_name=name,
            aadhar_number=aadhar_number,
            dob=dob,
            vehicle_number=vehicle_number,
            vehicle_type=vehicle_type,
            email=email,
            phone=phone,
            toll_card_balance=0.0,
            is_stolen=False
        )

        db.session.add(new_vehicle)
        db.session.commit()

        return render_template("register.html", message="✅ Vehicle registered successfully!")

    return render_template("register.html")


@user_bp.route("/recharge", methods=["GET", "POST"])
def recharge():
    vehicle = None
    message = None
    error = None

    if request.method == "POST":
        action = request.form.get("action")
        vehicle_number = request.form.get("vehicle_number")

        if action == "search":
            vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number).first()
            if not vehicle:
                error = "Vehicle not found."

        elif action == "recharge":
            amount = request.form.get("amount")
            vehicle = Vehicle.query.filter_by(vehicle_number=vehicle_number).first()
            if vehicle:
                try:
                    vehicle.toll_card_balance += float(amount)
                    db.session.commit()
                    message = f"Recharge successful! New Balance: ₹{vehicle.toll_card_balance}"
                except Exception as e:
                    db.session.rollback()
                    error = f"Error during recharge: {e}"
            else:
                error = "Vehicle not found."

    return render_template("recharge.html", vehicle=vehicle, message=message, error=error)

@user_bp.route("/complaint", methods=["GET", "POST"])
def complaint():
    vehicle = None
    message = None
    error = None

    if request.method == "POST":
        action = request.form.get("action")
        plate = request.form.get("vehicle_number").strip().upper()

        # Find Vehicle
        vehicle = Vehicle.query.filter_by(vehicle_number=plate).first()
        if not vehicle:
            return render_template("complaint.html", error="❌ Vehicle not found!")

        # Report Theft
        if action == "report":
            if vehicle.is_stolen:
                error = "⚠️ This vehicle is already reported stolen!"
            else:
                vehicle.is_stolen = True
                db.session.commit()
                message = f"✅ Theft reported successfully for vehicle {vehicle.vehicle_number}"

    return render_template("complaint.html", vehicle=vehicle, message=message, error=error)
