import os

class Config :
    # Secret key สำหรับ JWT Token (ควรเปลี่ยนเป็นค่าสุ่มในงานจริง)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hotel-secret-key-2024'

    # ที่อยู่ไฟล์ Database
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'

    # ปิด tracking การเปลี่ยนแปลงของ SQLAlchemy (ประหยัด memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT Token หมดอายุใน 1 วัน
    JWT_ACCESS_TOKEN_EXPIRES = 86400

    # Email settings (ตั้งค่าทีหลัง Phase 4)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')