from flask import Flask
from db.models import db
from user.routes import user_bp  # import your routes with Blueprint

def create_app():
    app = Flask(__name__)

    # ---------------------------
    # Database Configuration
    # ---------------------------
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Rrmdn%407267@localhost:3306/tollbooth'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    #app.config['SECRET_KEY'] = 'your_secret_key_here'  # optional, useful for forms/sessions

    # Initialize DB
    db.init_app(app)
    with app.app_context():
        db.create_all()
    # ---------------------------
    # Register Blueprints
    # ---------------------------
    app.register_blueprint(user_bp)

    return app

# ---------------------------
# Entry Point
# ---------------------------
if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()  # creates tables if they don't exist
    app.run(debug=True, port=5000)
