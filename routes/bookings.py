from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date

from models import db, Booking, Room, User

bookings_bp = Blueprint('bookings', __name__)


def is_admin_or_staff(user_id):
    user = User.query.get(user_id)
    return user and user.role in ['admin', 'staff']


# ==================== จองห้องพัก (Customer) ====================
@bookings_bp.route('/', methods=['POST'])
@jwt_required()
def create_booking():
    user_id = get_jwt_identity()
    data    = request.get_json()

    # ตรวจสอบข้อมูลครบไหม
    if not data.get('room_id') or not data.get('check_in') or not data.get('check_out'):
        return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบ'}), 400

    # หาห้องที่ต้องการจอง
    room = Room.query.filter_by(id=data['room_id'], is_deleted=False).first()
    if not room:
        return jsonify({'message': 'ไม่พบห้องพัก'}), 404

    # ตรวจสอบว่าห้องว่างไหม
    if room.status != 'available':
        return jsonify({'message': 'ห้องนี้ไม่ว่างในขณะนี้'}), 400

    # แปลงวันที่
    try:
        check_in  = date.fromisoformat(data['check_in'])   # "2026-04-01"
        check_out = date.fromisoformat(data['check_out'])  # "2026-04-03"
    except ValueError:
        return jsonify({'message': 'รูปแบบวันที่ไม่ถูกต้อง (YYYY-MM-DD)'}), 400

    # check_out ต้องหลัง check_in
    if check_out <= check_in:
        return jsonify({'message': 'วันเช็คเอาท์ต้องหลังวันเช็คอิน'}), 400

    # ตรวจสอบว่าช่วงวันนั้นมีคนจองแล้วไหม
    overlap = Booking.query.filter(
        Booking.room_id    == data['room_id'],
        Booking.is_deleted == False,
        Booking.status     != 'cancelled',
        Booking.check_in   < check_out,
        Booking.check_out  > check_in
    ).first()

    if overlap:
        return jsonify({'message': 'ห้องนี้ถูกจองในช่วงวันดังกล่าวแล้ว'}), 409

    # คำนวณราคารวม
    nights      = (check_out - check_in).days
    total_price = nights * room.price

    new_booking = Booking(
        user_id     = user_id,
        room_id     = data['room_id'],
        check_in    = check_in,
        check_out   = check_out,
        total_price = total_price,
        status      = 'pending'
    )

    db.session.add(new_booking)
    db.session.commit()

    return jsonify({
        'message':    'จองห้องพักสำเร็จ!',
        'booking':    new_booking.to_dict(),
        'nights':     nights,
        'total_price': total_price
    }), 201


# ==================== ดูการจองของตัวเอง (Customer) ====================
@bookings_bp.route('/my', methods=['GET'])
@jwt_required()
def my_bookings():
    user_id  = get_jwt_identity()
    bookings = Booking.query.filter_by(
        user_id    = user_id,
        is_deleted = False
    ).all()

    return jsonify({
        'bookings': [b.to_dict() for b in bookings]
    }), 200


# ==================== ดูการจองทั้งหมด (Admin/Staff) ====================
@bookings_bp.route('/', methods=['GET'])
@jwt_required()
def get_all_bookings():
    if not is_admin_or_staff(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    bookings = Booking.query.filter_by(is_deleted=False).all()

    return jsonify({
        'bookings': [b.to_dict() for b in bookings]
    }), 200


# ==================== ดูการจองเดียว ====================
@bookings_bp.route('/<int:booking_id>', methods=['GET'])
@jwt_required()
def get_booking(booking_id):
    user_id = get_jwt_identity()
    user    = User.query.get(user_id)

    booking = Booking.query.filter_by(
        id         = booking_id,
        is_deleted = False
    ).first()

    if not booking:
        return jsonify({'message': 'ไม่พบการจอง'}), 404

    # Customer ดูได้เฉพาะการจองของตัวเอง
    if user.role == 'customer' and str(booking.user_id) != str(user_id):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    return jsonify({'booking': booking.to_dict()}), 200


# ==================== ยืนยันการจอง (Admin/Staff) ====================
@bookings_bp.route('/<int:booking_id>/confirm', methods=['PUT'])
@jwt_required()
def confirm_booking(booking_id):
    if not is_admin_or_staff(get_jwt_identity()):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    booking = Booking.query.filter_by(
        id         = booking_id,
        is_deleted = False
    ).first()

    if not booking:
        return jsonify({'message': 'ไม่พบการจอง'}), 404

    if booking.status != 'pending':
        return jsonify({'message': 'สามารถยืนยันได้เฉพาะการจองที่รอดำเนินการเท่านั้น'}), 400

    booking.status = 'confirmed'
    db.session.commit()

    return jsonify({
        'message': 'ยืนยันการจองสำเร็จ!',
        'booking': booking.to_dict()
    }), 200


# ==================== ยกเลิกการจอง ====================
@bookings_bp.route('/<int:booking_id>/cancel', methods=['PUT'])
@jwt_required()
def cancel_booking(booking_id):
    user_id = get_jwt_identity()
    user    = User.query.get(user_id)

    booking = Booking.query.filter_by(
        id         = booking_id,
        is_deleted = False
    ).first()

    if not booking:
        return jsonify({'message': 'ไม่พบการจอง'}), 404

    # Customer ยกเลิกได้เฉพาะการจองของตัวเอง
    if user.role == 'customer' and str(booking.user_id) != str(user_id):
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    if booking.status == 'cancelled':
        return jsonify({'message': 'การจองนี้ถูกยกเลิกแล้ว'}), 400

    booking.status = 'cancelled'
    db.session.commit()

    return jsonify({
        'message': 'ยกเลิกการจองสำเร็จ!',
        'booking': booking.to_dict()
    }), 200


# ==================== Soft Delete (Admin) ====================
@bookings_bp.route('/<int:booking_id>', methods=['DELETE'])
@jwt_required()
def delete_booking(booking_id):
    user_id = get_jwt_identity()
    user    = User.query.get(user_id)

    if user.role != 'admin':
        return jsonify({'message': 'ไม่มีสิทธิ์เข้าถึง'}), 403

    booking = Booking.query.filter_by(
        id         = booking_id,
        is_deleted = False
    ).first()

    if not booking:
        return jsonify({'message': 'ไม่พบการจอง'}), 404

    booking.is_deleted = True
    db.session.commit()

    return jsonify({'message': 'ลบการจองสำเร็จ!'}), 200