from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from db.models import db, Admin

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register_admin():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if Admin.query.filter_by(username=username).first():
            return render_template("admin_register.html", error="Username exists")

        admin = Admin(
            username=username,
            password=generate_password_hash(password)
        )
        db.session.add(admin)
        db.session.commit()

        return redirect(url_for("toll.auth.login_admin"))

    return render_template("admin_register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login_admin():
    if request.method == "POST":
        admin = Admin.query.filter_by(
            username=request.form["username"]
        ).first()

        if not admin or not check_password_hash(admin.password, request.form["password"]):
            return render_template("admin_login.html", error="Invalid credentials")

        session["admin"] = admin.username
        return redirect(url_for("toll.dashboard.dashboard"))

    return render_template("admin_login.html")


@auth_bp.route("/logout")
def logout_admin():
    session.pop("admin", None)
    return redirect(url_for("toll.auth.login_admin"))
