from flask_sqlalchemy import SQLAlchemy
from datetime import datetime , timezone , timedelta
ICT = timezone(timedelta(hours=7))

db = SQLAlchemy()

# ==================== ตารางผู้ใช้ ====================
class User(db.Model) :
    __tablename__ = 'users'
    id = db.Column(db.Integer , primary_key=True)
    name = db.Column(db.String(100) , nullable=True)
    email = db.Column(db.String(120) , unique=True , nullable=True)
    password = db.Column(db.String(200) , nullable=True)
    # role: 'customer', 'staff', 'admin'
    role = db.Column(db.String(20) , default='customer')
    created_at = db.Column(db.DateTime , default=datetime.now(timezone.utc))

    def to_dict(self) :
        return {
            'id' : self.id ,
            'name' : self.name ,
            'email' : self.email ,
            'role' : self.role ,
            'created_at': self.created_at.replace(tzinfo=timezone.utc)
                          .astimezone(ICT)
                          .strftime('%Y-%m-%d %H:%M:%S')        

        }
    

# ==================== ตารางห้องพัก ====================

class Room(db.Model):
    __tablename__ = 'rooms'
    
    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(100), nullable=False)   # เช่น "ห้อง 101"
    type     = db.Column(db.String(50), nullable=False)    # Standard/Deluxe/Suite
    price    = db.Column(db.Float, nullable=False)
    # status: 'available', 'maintenance'
    status   = db.Column(db.String(20), default='available')
    description = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'price': self.price,
            'status': self.status,
            'description': self.description
        }
    
# ==================== ตารางการจอง ====================

class Booking(db.Model):
    __tablename__ = 'bookings'
    
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    room_id    = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    check_in   = db.Column(db.Date, nullable=False)
    check_out  = db.Column(db.Date, nullable=False)
    # status: 'pending', 'confirmed', 'cancelled'
    status     = db.Column(db.String(20), default='pending')
    total_price = db.Column(db.Float)
    created_at = db.Column(db.DateTime , default=datetime.now(timezone.utc))
                
    
    # เชื่อมกับตารางอื่น ให้ดึงข้อมูลได้ทันที เช่น booking.user.name
    user = db.relationship('User', backref='bookings')
    room = db.relationship('Room', backref='bookings')

    def to_dict(self):
        return {
            'id': self.id,
            'user': self.user.to_dict(),
            'room': self.room.to_dict(),
            'check_in': str(self.check_in),
            'check_out': str(self.check_out),
            'status': self.status,
            'total_price': self.total_price ,
            'created_at': self.created_at.replace(tzinfo=timezone.utc)
                          .astimezone(ICT)
                          .strftime('%Y-%m-%d %H:%M:%S')
        }
    
# ==================== ตารางพนักงาน ====================
class Staff(db.Model):
    __tablename__ = 'staff'
    
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    department = db.Column(db.String(100))  # เช่น แม่บ้าน, แผนกต้อนรับ
    
    user = db.relationship('User', backref='staff_profile')


# ==================== ตารางมอบหมายงาน ====================
class Assignment(db.Model):
    __tablename__ = 'assignments'
    
    id         = db.Column(db.Integer, primary_key=True)
    staff_id   = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    note       = db.Column(db.Text)
    created_at = db.Column(db.DateTime , default=datetime.now(timezone.utc))
    
    staff   = db.relationship('Staff', backref='assignments')
    booking = db.relationship('Booking', backref='assignments')