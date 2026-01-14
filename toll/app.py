from flask import Flask
from db.models import db
from toll.routes import toll_bp
from toll.extensions import mail
def create_app():
    app = Flask(__name__)

    # Secret key for session handling
    app.config["SECRET_KEY"] = "supersecretkey"

    # MySQL Database connection
    app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:Rrmdn%407267@localhost:3306/tollbooth"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAIL_SERVER"] = "smtp.gmail.com"
    app.config["MAIL_PORT"] = 587
    app.config["MAIL_USE_TLS"] = True
    app.config["MAIL_USERNAME"] = "hamsashamba@gmail.com"
    app.config["MAIL_PASSWORD"] = "tzsverqlvdoazpre"
    app.config["MAIL_DEFAULT_SENDER"] = "ANPR alerts <hamsashamba@gmail.com>"

    # Initialize database
    db.init_app(app)
    mail.init_app(app)

    with app.app_context():
        db.create_all()

    # Register routes
    app.register_blueprint(toll_bp)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5001)
