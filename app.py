import os
from datetime import date

from flask import Flask, render_template

from config import Config
from models import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(os.path.join(config_class.BASE_DIR, "instance"), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.medicines import medicines_bp
    from routes.refills import refills_bp
    from routes.analytics import analytics_bp
    from routes.family import family_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(medicines_bp)
    app.register_blueprint(refills_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(family_bp)

    @app.context_processor
    def inject_globals():
        from flask_login import current_user

        family_members = current_user.family_members if current_user.is_authenticated else []
        return {"nav_family_members": family_members, "current_year": date.today().year}

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
