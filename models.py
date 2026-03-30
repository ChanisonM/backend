from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone, timedelta

db = SQLAlchemy()

ICT = timezone(timedelta(hours=7))
_now = lambda: datetime.now(timezone.utc)

def to_ict(dt):
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc).astimezone(ICT).strftime('%Y-%m-%d %H:%M:%S')


# ==================== ตารางผู้ใช้ ====================
class User(db.Model):
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    password   = db.Column(db.String(200), nullable=False)
    role       = db.Column(db.String(20), default='customer')
    created_at = db.Column(db.DateTime, default=_now)
    is_deleted = db.Column(db.Boolean, default=False)   # ← Soft Delete

    def to_dict(self):
        return {
            'id':         self.id,
            'name':       self.name,
            'email':      self.email,
            'role':       self.role,
            'created_at': to_ict(self.created_at)
        }


# ==================== ตารางห้องพัก ====================
class Room(db.Model):
    __tablename__ = 'rooms'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), nullable=False)
    type        = db.Column(db.String(50), nullable=False)
    price       = db.Column(db.Float, nullable=False)
    status      = db.Column(db.String(20), default='available')
    description = db.Column(db.Text)
    image       = db.Column(db.String(300))
    created_by  = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at  = db.Column(db.DateTime, default=_now)
    is_deleted  = db.Column(db.Boolean, default=False)  # ← Soft Delete

    creator = db.relationship('User', backref='rooms_created')

    def to_dict(self):
        return {
            'id':          self.id,
            'name':        self.name,
            'type':        self.type,
            'price':       self.price,
            'status':      self.status,
            'description': self.description,
            'image':       self.image,
            'created_by':  self.creator.name if self.creator else None,
            'created_at':  to_ict(self.created_at)
        }


# ==================== ตารางการจอง ====================
class Booking(db.Model):
    __tablename__ = 'bookings'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    room_id     = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    check_in    = db.Column(db.Date, nullable=False)
    check_out   = db.Column(db.Date, nullable=False)
    status      = db.Column(db.String(20), default='pending')
    total_price = db.Column(db.Float)
    created_at  = db.Column(db.DateTime, default=_now)
    is_deleted  = db.Column(db.Boolean, default=False)  # ← Soft Delete

    user = db.relationship('User', backref='bookings')
    room = db.relationship('Room', backref='bookings')

    def to_dict(self):
        return {
            'id':          self.id,
            'user':        self.user.to_dict(),
            'room':        self.room.to_dict(),
            'check_in':    str(self.check_in),
            'check_out':   str(self.check_out),
            'status':      self.status,
            'total_price': self.total_price,
            'created_at':  to_ict(self.created_at)
        }


# ==================== ตารางพนักงาน ====================
class Staff(db.Model):
    __tablename__ = 'staff'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    department = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=_now)
    is_deleted = db.Column(db.Boolean, default=False)  # ← Soft Delete

    user = db.relationship('User', backref='staff_profile')

    def to_dict(self):
        return {
            'id':         self.id,
            'name':       self.user.name if self.user else None,
            'email':      self.user.email if self.user else None,
            'department': self.department,
            'created_at': to_ict(self.created_at)
        }


# ==================== ตารางมอบหมายงาน ====================
class Assignment(db.Model):
    __tablename__ = 'assignments'

    id         = db.Column(db.Integer, primary_key=True)
    staff_id   = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    note       = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=_now)
    is_deleted = db.Column(db.Boolean, default=False)  # ← Soft Delete

    staff   = db.relationship('Staff', backref='assignments')
    booking = db.relationship('Booking', backref='assignments')

    def to_dict(self):
        return {
            'id':         self.id,
            'staff':      self.staff.to_dict() if self.staff else None,
            'booking':    self.booking.to_dict() if self.booking else None,
            'note':       self.note,
            'created_at': to_ict(self.created_at)
        }

# ## สรุปสิ่งที่เปลี่ยน

# ✅ to_ict()   → รวม function แปลงเวลาไว้ที่เดียว ไม่ต้องเขียนซ้ำทุก Model