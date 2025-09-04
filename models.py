import uuid
from datetime import datetime
from app import db
from sqlalchemy.dialects.sqlite import TEXT

class Doctor(db.Model):
    __tablename__ = 'doctors'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    mobile_number = db.Column(db.String(20), unique=True, nullable=False)
    is_mobile_verified = db.Column(db.Boolean, default=False)
    whatsapp_number = db.Column(db.String(20), unique=True, nullable=True)
    clinic_name = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    queries = db.relationship('Query', backref='doctor', lazy=True)
    whatsapp_messages = db.relationship('WhatsAppMessage', backref='doctor', lazy=True)
    
    def __repr__(self):
        return f'<Doctor {self.name}>'

class Patient(db.Model):
    __tablename__ = 'patients'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    queries = db.relationship('Query', backref='patient', lazy=True)
    
    def __repr__(self):
        return f'<Patient {self.name}>'

class Query(db.Model):
    __tablename__ = 'queries'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    doctor_id = db.Column(db.String(36), db.ForeignKey('doctors.id'), nullable=False)
    patient_id = db.Column(db.String(36), db.ForeignKey('patients.id'), nullable=False)
    text = db.Column(TEXT, nullable=False)
    query_type = db.Column(db.String(20), default='routine')  # routine | escalation
    ai_response = db.Column(TEXT, nullable=True)
    doctor_response = db.Column(TEXT, nullable=True)
    status = db.Column(db.String(20), default='open')  # open | ai_resolved | doctor_review | closed
    feedback = db.Column(db.String(10), nullable=True)  # yes | no | null
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    prescriptions = db.relationship('Prescription', backref='query', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Query {self.id}>'

class Prescription(db.Model):
    __tablename__ = 'prescriptions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    query_id = db.Column(db.String(36), db.ForeignKey('queries.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_content = db.Column(TEXT, nullable=True)  # Store base64 encoded content for prototype
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Prescription {self.filename}>'

class OTPVerification(db.Model):
    __tablename__ = 'otp_verifications'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    phone_number = db.Column(db.String(20), nullable=False)
    otp_code = db.Column(db.String(6), nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    attempts = db.Column(db.Integer, default=0)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def is_expired(self):
        return datetime.utcnow() > self.expires_at
    
    def __repr__(self):
        return f'<OTPVerification {self.phone_number}>'

class WhatsAppMessage(db.Model):
    __tablename__ = 'whatsapp_messages'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    doctor_id = db.Column(db.String(36), db.ForeignKey('doctors.id'), nullable=False)
    patient_phone = db.Column(db.String(20), nullable=False)
    patient_name = db.Column(db.String(100), nullable=True)
    message_text = db.Column(TEXT, nullable=False)
    message_type = db.Column(db.String(20), default='incoming')  # incoming | outgoing
    sender = db.Column(db.String(20), default='patient')  # patient | doctor | ai
    ai_response = db.Column(TEXT, nullable=True)
    doctor_response = db.Column(TEXT, nullable=True)
    status = db.Column(db.String(20), default='new')  # new | ai_replied | doctor_replied | escalated
    is_escalated = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<WhatsAppMessage {self.id}>'
