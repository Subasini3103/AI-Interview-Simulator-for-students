from flask import Flask
from app.extensions import db, login_manager
from app.config import Config


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    from app.routes.auth_routes import auth_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.interview_routes import interview_bp
    from app.routes.evaluation_routes import evaluation_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(interview_bp, url_prefix="/interview")
    app.register_blueprint(evaluation_bp, url_prefix="/evaluation")

    from app.routes import main_routes
    app.register_blueprint(main_routes.main_bp)

    with app.app_context():
        db.create_all()
        from app.utils.seed import seed_data
        seed_data()

    return app
