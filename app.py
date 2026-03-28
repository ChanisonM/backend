from flask import Flask
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_mail import Mail

from config import Config
from models import db

jwt = JWTManager()
mail = Mail()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)
    CORS(app)

    from routes.auth     import auth_bp
    from routes.rooms    import rooms_bp
    from routes.bookings import bookings_bp
    from routes.staff    import staff_bp

    app.register_blueprint(auth_bp,     url_prefix='/api/auth')
    app.register_blueprint(rooms_bp,    url_prefix='/api/rooms')
    app.register_blueprint(bookings_bp, url_prefix='/api/bookings')
    app.register_blueprint(staff_bp,    url_prefix='/api/staff')

    with app.app_context():
        db.create_all()
        print("✅ Database ready!")

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)