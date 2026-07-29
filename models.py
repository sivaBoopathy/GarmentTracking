"""
Database models for Garment Bundle Tracking System.
Tables: Users, Bundles, Operations, Departments, DailyReports
"""
from datetime import datetime
from database import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    """Users table for role-based system authentication."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    department = db.Column(db.String(50), nullable=False, default='Admin') # Cutting, Sewing, Checking, Finishing, Packing, Admin
    role = db.Column(db.String(20), nullable=False, default='Supervisor') # Admin, Supervisor

    def set_password(self, raw_password):
        """Hash and set user password."""
        self.password = generate_password_hash(raw_password, method='pbkdf2:sha256')

    def check_password(self, raw_password):
        """Verify user password against stored hash."""
        return check_password_hash(self.password, raw_password)

    def to_dict(self):
        """Return dictionary representation of user."""
        return {
            'id': self.id,
            'username': self.username,
            'department': self.department,
            'role': self.role
        }

class Department(db.Model):
    """Department master table defining factory workflow sequence."""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    sequence_order = db.Column(db.Integer, nullable=False)
    target_time_minutes = db.Column(db.Integer, default=60)

class Bundle(db.Model):
    """Bundles table storing garment lot details created by Cutting Supervisor."""
    __tablename__ = 'bundles'

    bundle_id = db.Column(db.String(50), primary_key=True)
    style_no = db.Column(db.String(50), nullable=False, index=True)
    po_no = db.Column(db.String(50), nullable=False, index=True)
    buyer = db.Column(db.String(100), nullable=False)
    color = db.Column(db.String(50), nullable=False)
    size = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    fabric = db.Column(db.String(100), nullable=False)
    created_date = db.Column(db.DateTime, default=datetime.now)
    supervisor_name = db.Column(db.String(100), nullable=False)
    remarks = db.Column(db.Text, nullable=True)
    current_department = db.Column(db.String(50), default='Cutting')
    current_status = db.Column(db.String(20), default='Pending') # Pending, Running, Completed
    qr_path = db.Column(db.String(255), nullable=True)

    # Relationship to tracking operations
    operations = db.relationship('Operation', backref='bundle', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        """Convert bundle record to JSON-serializable dictionary."""
        return {
            'bundle_id': self.bundle_id,
            'style_no': self.style_no,
            'po_no': self.po_no,
            'buyer': self.buyer,
            'color': self.color,
            'size': self.size,
            'quantity': self.quantity,
            'fabric': self.fabric,
            'created_date': self.created_date.strftime('%Y-%m-%d %H:%M:%S') if self.created_date else '',
            'supervisor_name': self.supervisor_name,
            'remarks': self.remarks or '',
            'current_department': self.current_department,
            'current_status': self.current_status,
            'qr_path': self.qr_path or ''
        }

class Operation(db.Model):
    """Operations table logging start/complete events per department per bundle."""
    __tablename__ = 'operations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bundle_id = db.Column(db.String(50), db.ForeignKey('bundles.bundle_id'), nullable=False, index=True)
    department = db.Column(db.String(50), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False, default=datetime.now)
    end_time = db.Column(db.DateTime, nullable=True)
    duration = db.Column(db.Float, nullable=True, default=0.0) # Duration in minutes
    supervisor = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Running') # Running, Completed
    is_delayed = db.Column(db.Boolean, default=False)

    def calculate_duration(self):
        """Calculate elapsed duration in minutes once completed."""
        if self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            self.duration = round(delta.total_seconds() / 60.0, 2)
            return self.duration
        return 0.0

    def to_dict(self):
        """Convert operation record to dictionary."""
        return {
            'id': self.id,
            'bundle_id': self.bundle_id,
            'department': self.department,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else '',
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else '',
            'duration': self.duration or 0.0,
            'supervisor': self.supervisor,
            'status': self.status,
            'is_delayed': self.is_delayed
        }

class DailyReport(db.Model):
    """Daily summary cache table for analytical performance queries."""
    __tablename__ = 'daily_reports'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    department = db.Column(db.String(50), nullable=False)
    total_bundles_processed = db.Column(db.Integer, default=0)
    total_pieces_processed = db.Column(db.Integer, default=0)
    avg_duration_minutes = db.Column(db.Float, default=0.0)
    delays_count = db.Column(db.Integer, default=0)
