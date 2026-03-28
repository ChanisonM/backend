from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
import bcrypt

from models import db, User

auth_bp = Blueprint('auth', __name__)


# ==================== REGISTER ====================
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    print(data)

    if not data.get('name') or not data.get('email') or not data.get('password'):
        return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบ'}), 400

    existing_user = User.query.filter_by(email=data['email']).first()
    if existing_user:
        return jsonify({'message': 'Email นี้ถูกใช้งานแล้ว'}), 409

    hashed_pw = bcrypt.hashpw(
        data['password'].encode('utf-8'),
        bcrypt.gensalt()
    ).decode('utf-8')

    # คำอธิบาย hashed_pw
    # แปลง password ให้เป็น Hash ก่อนบันทึก:
    # .encode('utf-8') — แปลง string → bytes (bcrypt ต้องการ bytes)
    # bcrypt.gensalt() — สร้างค่าสุ่มเพื่อทำให้ Hash ไม่ซ้ำกัน
    # .decode('utf-8') — แปลง bytes กลับ → string เพื่อเก็บใน DB

    new_user = User(
        name     = data['name'],
        email    = data['email'],
        password = hashed_pw,
        role     = data.get('role', 'customer')
    )

    db.session.add(new_user)
    db.session.commit()

    # คำอธิบาย
    #สร้าง User object แล้วบันทึกลง DB
    # db.session.add() — เตรียม object ไว้
    # db.session.commit() — บันทึกจริงๆ ลง DB

    return jsonify({
        'message': 'สมัครสมาชิกสำเร็จ!',
        'user': new_user.to_dict()
    }), 201


# ==================== LOGIN ====================
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data.get('email') or not data.get('password'):
        return jsonify({'message': 'กรุณากรอก email และ password'}), 400

    user = User.query.filter_by(email=data['email']).first()

    if not user or not bcrypt.checkpw(
        data['password'].encode('utf-8'),
        user.password.encode('utf-8')
    ):
        return jsonify({'message': 'Email หรือ Password ไม่ถูกต้อง'}), 401
    
    # คำอธิบาย
    # เช็ค 2 เงื่อนไขพร้อมกัน:
    # not user — ไม่เจอ email นี้ใน DB
    # not bcrypt.checkpw(...) — password ไม่ตรงกับที่ Hash ไว้

    token = create_access_token(identity=str(user.id))
    # คำอธิบาย
    # สร้าง JWT Token โดยเอา user.id ฝังไว้ใน Tokenทุกครั้งที่ Frontend ส่ง Token มา เราจะดึง id นี้ออกมาได้

    return jsonify({
        'message': 'เข้าสู่ระบบสำเร็จ!',
        'token': token,
        'user': user.to_dict()
    }), 200


# ==================== PROFILE ====================
@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    # คำอธิบาย
    #get_jwt_identity() — แกะ Token ออกมาได้ user.id ที่เราฝังไว้ตอน Login
    # User.query.get(user_id) — เอา id ไปหา User ใน DB

    if not user:
        return jsonify({'message': 'ไม่พบผู้ใช้'}), 404

    return jsonify({'user': user.to_dict()}), 200



# 🔄 สรุป Flow ทั้งหมด

# Register:
# Frontend ส่ง name/email/password 
#     → เช็คครบ/ซ้ำ 
#     → Hash password 
#     → บันทึก DB 
#     → ส่ง user กลับ

# Login:
# Frontend ส่ง email/password
#     → หา user ใน DB
#     → เช็ค password กับ Hash
#     → สร้าง Token
#     → ส่ง Token + user กลับ

# Profile:
# Frontend ส่ง Token ใน Header
#     → JWT แกะ Token → ได้ user_id
#     → หา user ใน DB
#     → ส่ง user กลับ