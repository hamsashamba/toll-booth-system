from flask import Blueprint, render_template,request, session, redirect, url_for,Response,send_file

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect(url_for("toll.auth.login_admin"))

    return render_template("dashboard.html", username=session["admin"])
