from app import create_app
from models import db, User, Room, Booking

app = create_app()

with app.app_context():

    # ==================== สร้างข้อมูลตัวอย่าง ====================

    # สร้าง User
    user = User(
        name     = "สมชาย ใจดี",
        email    = "somchai@gmail.com",
        password = "password123",   # ยังไม่ hash ตอนนี้ ทดสอบอย่างเดียว
        role     = "customer"
    )

    # สร้าง Room
    room = Room(
        name        = "ห้อง 101",
        type        = "Deluxe",
        price       = 1500.0,
        status      = "available",
        description = "ห้องวิวสวน ชั้น 1"
    )

    # บันทึกลง Database
    db.session.add(user)
    db.session.add(room)
    db.session.commit()
    print("✅ สร้าง User และ Room สำเร็จ!")

    # สร้าง Booking
    from datetime import date
    booking = Booking(
        user_id     = user.id,
        room_id     = room.id,
        check_in    = date(2024, 12, 1),
        check_out   = date(2024, 12, 3),
        status      = "pending",
        total_price = 3000.0
    )

    db.session.add(booking)
    db.session.commit()
    print("✅ สร้าง Booking สำเร็จ!")

    # ==================== ดึงข้อมูลออกมาดู ====================

    print("\n📋 ข้อมูล User ทั้งหมด:")
    users = User.query.all()
    for u in users:
        print(u.to_dict())

    print("\n🏨 ข้อมูล Room ทั้งหมด:")
    rooms = Room.query.all()
    for r in rooms:
        print(r.to_dict())

    print("\n📅 ข้อมูล Booking ทั้งหมด:")
    bookings = Booking.query.all()
    for b in bookings:
        print(b.to_dict())

    # ==================== ทดสอบ backref ====================

    print("\n🔗 ทดสอบ backref:")
    print(f"การจองทั้งหมดของ {user.name}: {user.bookings}")
    print(f"ชื่อผู้จอง booking แรก: {bookings[0].user.name}")
    print(f"ชื่อห้องของ booking แรก: {bookings[0].room.name}")