from flask import Blueprint

toll_bp = Blueprint("toll", __name__)

from .auth_routes import auth_bp
from .dashboard_routes import dashboard_bp
from .camera_routes import camera_bp
from .index_routes import index_bp

toll_bp.register_blueprint(index_bp)
toll_bp.register_blueprint(auth_bp)
toll_bp.register_blueprint(dashboard_bp)
toll_bp.register_blueprint(camera_bp)
