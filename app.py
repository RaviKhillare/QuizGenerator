from flask import Flask, render_template
from config import Config
from models import db
from flask_migrate import Migrate

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate = Migrate(app, db)

    # Import and register blueprints here later
    # from routes.auth import auth_bp
    # app.register_blueprint(auth_bp)

    @app.route('/')
    def index():
        return "Quiz Generator API is Running!"

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
