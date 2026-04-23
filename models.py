from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()

class Clinic(UserMixin, db.Model):
    """Clinic/Health Worker account"""
    __tablename__ = 'clinics'
    
    id = db.Column(db.Integer, primary_key=True)
    clinic_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20))  # For SMS alerts
    district = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    patients = db.relationship('Patient', backref='clinic', lazy=True)
    devices = db.relationship('BluetoothDevice', backref='clinic', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Patient(db.Model):
    """Patient being monitored"""
    __tablename__ = 'patients'
    
    id = db.Column(db.Integer, primary_key=True)
    clinic_id = db.Column(db.Integer, db.ForeignKey('clinics.id'))
    
    # Patient info
    full_name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    village = db.Column(db.String(100))
    contact_phone = db.Column(db.String(20))  # For emergency contact
    
    # Medical info
    condition = db.Column(db.String(200))  # e.g., "Post-surgery recovery"
    notes = db.Column(db.Text)  # General notes field
    
    # Vital thresholds (custom per patient)
    min_heart_rate = db.Column(db.Integer, default=60)
    max_heart_rate = db.Column(db.Integer, default=100)
    min_oxygen = db.Column(db.Integer, default=95)
    max_temperature = db.Column(db.Float, default=38.0)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    device_mac = db.Column(db.String(17))  # Bluetooth MAC address
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    vitals = db.relationship('VitalReading', backref='patient', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='patient', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'full_name': self.full_name,
            'age': self.age,
            'condition': self.condition,
            'village': self.village,
            'is_active': self.is_active
        }

class VitalReading(db.Model):
    """Store vital signs readings"""
    __tablename__ = 'vital_readings'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Vital signs
    heart_rate = db.Column(db.Integer)  # BPM
    blood_oxygen = db.Column(db.Integer)  # SpO2 %
    temperature = db.Column(db.Float)  # Celsius
    systolic = db.Column(db.Integer, nullable=True)  # Optional BP
    diastolic = db.Column(db.Integer, nullable=True)
    
    # Device info
    device_name = db.Column(db.String(50))
    battery_level = db.Column(db.Integer)
    
    def to_dict(self):
        return {
            'timestamp': self.timestamp.isoformat(),
            'heart_rate': self.heart_rate,
            'blood_oxygen': self.blood_oxygen,
            'temperature': self.temperature,
            'systolic': self.systolic,
            'diastolic': self.diastolic
        }

class Alert(db.Model):
    """Emergency alerts"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    
    alert_type = db.Column(db.String(50))  # 'critical', 'warning', 'info'
    title = db.Column(db.String(100))
    message = db.Column(db.Text)
    
    vital_type = db.Column(db.String(50))  # 'heart_rate', 'oxygen', 'temperature'
    value = db.Column(db.Float)
    threshold = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime)
    resolved_by = db.Column(db.String(100))
    
    def to_dict(self):
        return {
            'id': self.id,
            'alert_type': self.alert_type,
            'title': self.title,
            'message': self.message,
            'created_at': self.created_at.isoformat(),
            'is_resolved': self.is_resolved
        }

class BluetoothDevice(db.Model):
    """Registered Bluetooth health devices"""
    __tablename__ = 'bluetooth_devices'
    
    id = db.Column(db.Integer, primary_key=True)
    clinic_id = db.Column(db.Integer, db.ForeignKey('clinics.id'))
    
    device_name = db.Column(db.String(50))
    device_type = db.Column(db.String(50))  # 'pulse_oximeter', 'thermometer', 'bp_monitor'
    mac_address = db.Column(db.String(17), unique=True)
    
    is_active = db.Column(db.Boolean, default=True)
    last_seen = db.Column(db.DateTime)
    battery_level = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DoctorNote(db.Model):
    """Clinical notes added by healthcare workers"""
    __tablename__ = 'doctor_notes'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    clinic_id = db.Column(db.Integer, db.ForeignKey('clinics.id'))
    
    note = db.Column(db.Text, nullable=False)
    note_type = db.Column(db.String(50), default='general')  # 'general', 'diagnosis', 'treatment', 'followup'
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.String(100))
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    
    # Relationship - CHANGED backref name to 'clinical_notes' to avoid conflict
    patient = db.relationship('Patient', backref=db.backref('clinical_notes', lazy=True, cascade='all, delete-orphan'))
    clinic = db.relationship('Clinic', backref=db.backref('clinic_notes', lazy=True))
    
    def to_dict(self):
        return {
            'id': self.id,
            'note': self.note,
            'note_type': self.note_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by
        }