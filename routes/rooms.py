import os
from flask import Blueprint, request, jsonify, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

from models import db, Room, User

rooms_bp = Blueprint('rooms', __name__)

# ตั้งค่าโฟลเดอร์เก็บรูป
UPLOAD_FOLDER = 'uploads/rooms'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_admin(user_id):
    user = User.query.get(user_id)
    return user and user.role == 'admin'


# ==================== ดูห้องทั้งหมด ====================
@rooms_bp.route('/', methods=['GET'])
def get_rooms():
    # กรอง is_deleted=False เท่านั้น
    rooms = Room.query.filter_by(is_deleted=False).all()
    return jsonify({
        'rooms': [room.to_dict() for room in rooms]
    }), 200


# ==================== ดูห้องเดียว ====================
@rooms_bp.route('/<int:room_id>', methods=['GET'])
def get_room(room_id):
    room = Room.query.filter_by(id=room_id, is_deleted=False).first()

    if not room:
        return jsonify({'message': 'ไม่พบห้องพัก'}), 404

    return jsonify({'room': room.to_dict()}), 200


# ==================== เพิ่มห้อง (Admin) ====================
@rooms_bp.route('/', methods=['POST'])
@jwt_required()
def create_room():

    user_id = get_jwt_identity()   # ← เก็บ user_id ไว้ก่อน

    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    # รับข้อมูลแบบ form-data (รองรับทั้ง text + file)
    name        = request.form.get('name')
    type        = request.form.get('type')
    price       = request.form.get('price')
    description = request.form.get('description', '')
    image_path  = None

    if not name or not type or not price:
        return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบ'}), 400

    # จัดการไฟล์รูปภาพ
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            filename   = secure_filename(file.filename)
            image_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(image_path)

    new_room = Room(
        name        = name,
        type        = type,
        price       = float(price),
        description = description,
        image       = image_path,
        status      = 'available' ,
        created_by  = user_id
    )

    db.session.add(new_room)
    db.session.commit()

    return jsonify({
        'message': 'เพิ่มห้องพักสำเร็จ!',
        'room': new_room.to_dict()
    }), 201


# ==================== อัพโหลดรูปเพิ่มเติม ====================
@rooms_bp.route('/<int:room_id>/image', methods=['POST'])
@jwt_required()
def upload_image(room_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    room = Room.query.filter_by(id=room_id, is_deleted=False).first()
    if not room:
        return jsonify({'message': 'ไม่พบห้องพัก'}), 404

    if 'image' not in request.files:
        return jsonify({'message': 'ไม่พบไฟล์รูปภาพ'}), 400

    file = request.files['image']
    if not allowed_file(file.filename):
        return jsonify({'message': 'ไฟล์ต้องเป็น png, jpg, jpeg, webp เท่านั้น'}), 400

    filename   = secure_filename(file.filename)
    image_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(image_path)

    room.image = image_path
    db.session.commit()

    return jsonify({
        'message': 'อัพโหลดรูปสำเร็จ!',
        'room': room.to_dict()
    }), 200


# ==================== ดูรูปภาพ ====================
@rooms_bp.route('/image/<filename>', methods=['GET'])
def get_image(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# ==================== แก้ไขห้อง (Admin) ====================
@rooms_bp.route('/<int:room_id>', methods=['PUT'])
@jwt_required()
def update_room(room_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    room = Room.query.filter_by(id=room_id, is_deleted=False).first()
    if not room:
        return jsonify({'message': 'ไม่พบห้องพัก'}), 404

    data = request.get_json()

    if data.get('name'):        room.name        = data['name']
    if data.get('type'):        room.type        = data['type']
    if data.get('price'):       room.price       = data['price']
    if data.get('status'):      room.status      = data['status']
    if data.get('description'): room.description = data['description']

    db.session.commit()

    return jsonify({
        'message': 'แก้ไขห้องพักสำเร็จ!',
        'room': room.to_dict()
    }), 200


# ==================== Soft Delete (Admin) ====================
@rooms_bp.route('/<int:room_id>', methods=['DELETE'])
@jwt_required()
def delete_room(room_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    room = Room.query.filter_by(id=room_id, is_deleted=False).first()
    if not room:
        return jsonify({'message': 'ไม่พบห้องพัก'}), 404

    # ไม่ลบจริง แค่ mark ว่าถูกลบ
    room.is_deleted = True
    db.session.commit()

    return jsonify({'message': 'ลบห้องพักสำเร็จ!'}), 200


# ==================== กู้คืนห้อง (Admin) ====================
@rooms_bp.route('/<int:room_id>/restore', methods=['PUT'])
@jwt_required()
def restore_room(room_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    # หาห้องที่ถูก soft delete
    room = Room.query.filter_by(id=room_id, is_deleted=True).first()
    if not room:
        return jsonify({'message': 'ไม่พบห้องพักที่ถูกลบ'}), 404

    room.is_deleted = False
    db.session.commit()

    return jsonify({
        'message': 'กู้คืนห้องพักสำเร็จ!',
        'room': room.to_dict()
    }), 200