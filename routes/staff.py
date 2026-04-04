from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, Staff, User, Assignment, Booking

staff_bp = Blueprint('staff', __name__)


def is_admin(user_id):
    user = User.query.get(user_id)
    return user and user.role == 'admin'


# ==================== เพิ่มพนักงาน (Admin) ====================
@staff_bp.route('/', methods=['POST'])
@jwt_required()
def create_staff():
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    data = request.get_json()

    if not data.get('user_id') or not data.get('department'):
        return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบ'}), 400

    # ตรวจสอบว่า user มีอยู่จริงไหม
    user = User.query.filter_by(
        id         = data['user_id'],
        is_deleted = False
    ).first()

    if not user:
        return jsonify({'message': 'ไม่พบผู้ใช้'}), 404

    # ตรวจสอบว่าเป็น staff อยู่แล้วไหม
    existing = Staff.query.filter_by(
        user_id    = data['user_id'],
        is_deleted = False
    ).first()

    if existing:
        return jsonify({'message': 'ผู้ใช้นี้เป็นพนักงานอยู่แล้ว'}), 409

    # อัพเดท role เป็น staff
    user.role = 'staff'

    new_staff = Staff(
        user_id    = data['user_id'],
        department = data['department']
    )

    db.session.add(new_staff)
    db.session.commit()

    return jsonify({
        'message': 'เพิ่มพนักงานสำเร็จ!',
        'staff':   new_staff.to_dict()
    }), 201


# ==================== ดูพนักงานทั้งหมด (Admin) ====================
@staff_bp.route('/', methods=['GET'])
@jwt_required()
def get_all_staff():
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    staffs = Staff.query.filter_by(is_deleted=False).all()

    return jsonify({
        'staffs': [s.to_dict() for s in staffs]
    }), 200


# ==================== ดูพนักงานคนเดียว ====================
@staff_bp.route('/<int:staff_id>', methods=['GET'])
@jwt_required()
def get_staff(staff_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    staff = Staff.query.filter_by(
        id         = staff_id,
        is_deleted = False
    ).first()

    if not staff:
        return jsonify({'message': 'ไม่พบพนักงาน'}), 404

    return jsonify({'staff': staff.to_dict()}), 200


# ==================== แก้ไขแผนก (Admin) ====================
@staff_bp.route('/<int:staff_id>', methods=['PUT'])
@jwt_required()
def update_staff(staff_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    staff = Staff.query.filter_by(
        id         = staff_id,
        is_deleted = False
    ).first()

    if not staff:
        return jsonify({'message': 'ไม่พบพนักงาน'}), 404

    data = request.get_json()

    if data.get('department'):
        staff.department = data['department']

    db.session.commit()

    return jsonify({
        'message': 'แก้ไขข้อมูลพนักงานสำเร็จ!',
        'staff':   staff.to_dict()
    }), 200


# ==================== Soft Delete พนักงาน (Admin) ====================
@staff_bp.route('/<int:staff_id>', methods=['DELETE'])
@jwt_required()
def delete_staff(staff_id):
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    staff = Staff.query.filter_by(
        id         = staff_id,
        is_deleted = False
    ).first()

    if not staff:
        return jsonify({'message': 'ไม่พบพนักงาน'}), 404

    # เปลี่ยน role กลับเป็น customer
    staff.user.role = 'customer'
    staff.is_deleted = True
    db.session.commit()

    return jsonify({'message': 'ลบพนักงานสำเร็จ!'}), 200


# ==================== มอบหมายงาน (Admin) ====================
@staff_bp.route('/assign', methods=['POST'])
@jwt_required()
def assign_booking():
    if not is_admin(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    data = request.get_json()

    if not data.get('staff_id') or not data.get('booking_id'):
        return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบ'}), 400

    # ตรวจสอบว่า staff มีอยู่จริง
    staff = Staff.query.filter_by(
        id         = data['staff_id'],
        is_deleted = False
    ).first()

    if not staff:
        return jsonify({'message': 'ไม่พบพนักงาน'}), 404

    # ตรวจสอบว่า booking มีอยู่จริง
    booking = Booking.query.filter_by(
        id         = data['booking_id'],
        is_deleted = False
    ).first()

    if not booking:
        return jsonify({'message': 'ไม่พบการจอง'}), 404

    # ตรวจสอบว่ามอบหมายซ้ำไหม
    existing = Assignment.query.filter_by(
        staff_id   = data['staff_id'],
        booking_id = data['booking_id'],
        is_deleted = False
    ).first()

    if existing:
        return jsonify({'message': 'มอบหมายงานนี้ให้พนักงานคนนี้แล้ว'}), 409

    new_assignment = Assignment(
        staff_id   = data['staff_id'],
        booking_id = data['booking_id'],
        note       = data.get('note', '')
    )

    db.session.add(new_assignment)
    db.session.commit()

    return jsonify({
        'message':    'มอบหมายงานสำเร็จ!',
        'assignment': new_assignment.to_dict()
    }), 201


# ==================== ดูงานของพนักงาน ====================
@staff_bp.route('/<int:staff_id>/assignments', methods=['GET'])
@jwt_required()
def get_assignments(staff_id):
    user_id = get_jwt_identity()
    user    = User.query.get(user_id)

    # Admin ดูได้ทุกคน, Staff ดูได้เฉพาะของตัวเอง
    if user.role == 'staff':
        own_staff = Staff.query.filter_by(
            user_id    = user_id,
            is_deleted = False
        ).first()

        if not own_staff or str(own_staff.id) != str(staff_id):
            return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    assignments = Assignment.query.filter_by(
        staff_id   = staff_id,
        is_deleted = False
    ).all()

    return jsonify({
        'assignments': [a.to_dict() for a in assignments]
    }), 200