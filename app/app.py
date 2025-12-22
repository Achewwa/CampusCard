from flask import Flask
from config import Config
import db

from routes.auth_routes import bp as auth_bp
from routes.main_routes import bp as main_bp
from routes.me_routes import bp as me_bp
from routes.staff_routes import bp as staff_bp
from routes.admin_routes import bp as admin_bp

def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    app.teardown_appcontext(db.close_conn)

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(me_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(admin_bp)

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)