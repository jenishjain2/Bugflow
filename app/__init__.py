from flask import Flask
from .config import Config
from .models import db
from .utils.jwt_auth import get_current_user

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure upload folder exists
    import os
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions
    db.init_app(app)

    # Register Blueprints
    from .routes.auth_routes import auth_bp
    from .routes.dashboard_routes import dashboard_bp
    from .routes.issue_routes import issue_bp
    from .routes.project_routes import project_bp
    from .routes.user_routes import user_bp
    from .routes.api_routes import api_bp
    from .routes.sprint_routes import sprint_bp
    from .routes.attachment_routes import attachment_bp
    from .routes.analytics_routes import analytics_bp
    from .routes.integration_routes import integration_bp
    from .routes.milestone4_routes import milestone4_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(issue_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(sprint_bp)
    app.register_blueprint(attachment_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(integration_bp)
    app.register_blueprint(milestone4_bp)

    # Context processor to make current user available across all Jinja templates
    @app.context_processor
    def inject_user():
        user = get_current_user()
        return {
            "current_user": user,
            "is_admin": user.role == "Admin" if user else False,
            "is_pm": user.role == "Project Manager" if user else False,
            "is_dev": user.role == "Developer" if user else False,
            "is_tester": user.role == "Tester" if user else False,
        }

    # Initialize tables and seed default data
    with app.app_context():
        db.create_all()
        from .utils.seed import seed_database
        try:
            seed_database()
        except Exception as e:
            app.logger.warning(f"Seed notice: {e}")

    return app
