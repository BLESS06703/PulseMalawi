from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Clinic, Patient, VitalReading, Alert, BluetoothDevice
from alert_system import AlertSystem
from security import SecurityManager
from datetime import datetime, timedelta
import json
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'pulse-malawi-secret-key-2024-mw'

# Database Configuration - Termux Compatible (Uses home directory)
HOME_DIR = os.path.expanduser('~')
DB_PATH = os.path.join(HOME_DIR, 'pulse_malawi.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'index'
login_manager.login_message = 'Please log in to access Pulse Malawi.'

# Initialize alert system
alert_system = AlertSystem()

@login_manager.user_loader
def load_user(user_id):
    return Clinic.query.get(int(user_id))

# Create database tables
with app.app_context():
    db.create_all()
    # Create default clinic if not exists
    if not Clinic.query.filter_by(username='pulse_clinic').first():
        default_clinic = Clinic(
            clinic_name='Pulse Malawi Demo Clinic',
            username='pulse_clinic',
            phone='+265892477118',
            district='Lilongwe'
        )
        default_clinic.set_password('pulse123')
        db.session.add(default_clinic)
        db.session.commit()
        print('✅ Default clinic created: pulse_clinic / pulse123')

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    clinic = Clinic.query.filter_by(username=username).first()
    
    if clinic and clinic.check_password(password):
        login_user(clinic, remember=True)
        SecurityManager.log_security_event('LOGIN_SUCCESS', clinic.id, f'Clinic logged in: {username}')
        return jsonify({'success': True, 'message': 'Welcome to Pulse Malawi!'})
    
    SecurityManager.log_security_event('LOGIN_FAILED', 'unknown', f'Failed login attempt: {username}')
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    
    if Clinic.query.filter_by(username=data.get('username')).first():
        return jsonify({'success': False, 'message': 'Username already exists'}), 400
    
    clinic = Clinic(
        clinic_name=data.get('clinic_name'),
        username=data.get('username'),
        phone=data.get('phone'),
        district=data.get('district')
    )
    clinic.set_password(data.get('password'))
    db.session.add(clinic)
    db.session.commit()
    
    SecurityManager.log_security_event('CLINIC_REGISTERED', clinic.id, f'New clinic: {clinic.clinic_name}')
    
    login_user(clinic)
    return jsonify({'success': True, 'message': 'Clinic registered!'})

@app.route('/logout')
@login_required
def logout():
    SecurityManager.log_security_event('LOGOUT', current_user.id, f'Clinic logged out')
    logout_user()
    return redirect(url_for('index'))

# ============================================
# DASHBOARD & PATIENT MANAGEMENT
# ============================================

@app.route('/dashboard')
@login_required
def dashboard():
    patients = Patient.query.filter_by(clinic_id=current_user.id, is_active=True).all()
    
    # Get recent vitals for each patient
    patient_data = []
    for patient in patients:
        last_reading = VitalReading.query.filter_by(patient_id=patient.id)\
                           .order_by(VitalReading.timestamp.desc()).first()
        
        active_alerts = Alert.query.filter_by(patient_id=patient.id, is_resolved=False).count()
        
        patient_data.append({
            'patient': patient,
            'last_reading': last_reading,
            'active_alerts': active_alerts
        })
    
    recent_alerts = Alert.query.join(Patient).filter(
        Patient.clinic_id == current_user.id,
        Alert.is_resolved == False
    ).order_by(Alert.created_at.desc()).limit(10).all()
    
    return render_template('dashboard.html',
                         clinic=current_user,
                         patient_data=patient_data,
                         recent_alerts=recent_alerts)

@app.route('/api/patients', methods=['GET'])
@login_required
def get_patients():
    patients = Patient.query.filter_by(clinic_id=current_user.id, is_active=True).all()
    return jsonify([p.to_dict() for p in patients])

@app.route('/api/patients', methods=['POST'])
@login_required
def add_patient():
    data = request.json
    
    patient = Patient(
        clinic_id=current_user.id,
        full_name=data['full_name'],
        age=data.get('age'),
        gender=data.get('gender'),
        village=data.get('village'),
        contact_phone=data.get('contact_phone'),
        condition=data.get('condition'),
        notes=data.get('notes'),
        device_mac=data.get('device_mac'),
        min_heart_rate=data.get('min_heart_rate', 60),
        max_heart_rate=data.get('max_heart_rate', 100),
        min_oxygen=data.get('min_oxygen', 95),
        max_temperature=data.get('max_temperature', 38.0)
    )
    db.session.add(patient)
    db.session.commit()
    
    SecurityManager.log_security_event('PATIENT_ADDED', current_user.id, f'New patient: {patient.full_name}')
    
    return jsonify({'success': True, 'patient': patient.to_dict()})

@app.route('/api/patients/<int:patient_id>', methods=['PUT'])
@login_required
def update_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    if 'is_active' in data:
        patient.is_active = data['is_active']
    if 'device_mac' in data:
        patient.device_mac = data['device_mac']
    if 'min_heart_rate' in data:
        patient.min_heart_rate = data['min_heart_rate']
    if 'max_heart_rate' in data:
        patient.max_heart_rate = data['max_heart_rate']
    if 'min_oxygen' in data:
        patient.min_oxygen = data['min_oxygen']
    if 'max_temperature' in data:
        patient.max_temperature = data['max_temperature']
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/patients/<int:patient_id>', methods=['DELETE'])
@login_required
def delete_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    patient.is_active = False
    db.session.commit()
    
    SecurityManager.log_security_event('PATIENT_DEACTIVATED', current_user.id, f'Patient: {patient.full_name}')
    
    return jsonify({'success': True})

@app.route('/patient/<int:patient_id>')
@login_required
def patient_view(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return redirect(url_for('dashboard'))
    
    # Get last 24 hours of vitals
    since = datetime.utcnow() - timedelta(hours=24)
    vitals = VitalReading.query.filter_by(patient_id=patient_id)\
               .filter(VitalReading.timestamp >= since)\
               .order_by(VitalReading.timestamp.asc()).all()
    
    alerts = Alert.query.filter_by(patient_id=patient_id)\
             .order_by(Alert.created_at.desc()).limit(20).all()
    
    return render_template('patient_view.html',
                         patient=patient,
                         vitals=vitals,
                         alerts=alerts)

# ============================================
# DOCTOR NOTES ROUTES
# ============================================

@app.route('/api/patient/<int:patient_id>/notes', methods=['GET'])
@login_required
def get_patient_notes(patient_id):
    """Get all notes for a patient"""
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    from models import DoctorNote
    notes = DoctorNote.query.filter_by(patient_id=patient_id)\
                .order_by(DoctorNote.created_at.desc()).all()
    
    return jsonify([n.to_dict() for n in notes])

@app.route('/api/patient/<int:patient_id>/notes', methods=['POST'])
@login_required
def add_patient_note(patient_id):
    """Add a clinical note to patient record"""
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    from models import DoctorNote
    
    note = DoctorNote(
        patient_id=patient_id,
        clinic_id=current_user.id,
        note=data.get('note'),
        note_type=data.get('note_type', 'general'),
        created_by=current_user.clinic_name
    )
    db.session.add(note)
    db.session.commit()
    
    SecurityManager.log_security_event('NOTE_ADDED', current_user.id, 
                                       f'Note added for patient {patient.full_name}')
    
    return jsonify({'success': True, 'note': note.to_dict()})

@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
@login_required
def delete_note(note_id):
    """Delete a clinical note"""
    from models import DoctorNote
    note = DoctorNote.query.get_or_404(note_id)
    
    if note.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    db.session.delete(note)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/notes/<int:note_id>', methods=['PUT'])
@login_required
def update_note(note_id):
    """Update a clinical note"""
    from models import DoctorNote
    note = DoctorNote.query.get_or_404(note_id)
    
    if note.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    note.note = data.get('note', note.note)
    note.note_type = data.get('note_type', note.note_type)
    note.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({'success': True, 'note': note.to_dict()})

# ============================================
# DEVICES & REPORTS PAGES
# ============================================

@app.route('/devices')
@login_required
def devices_page():
    """Bluetooth device management page"""
    return render_template('devices.html')

@app.route('/reports')
@login_required
def reports_page():
    """Reports and analytics page"""
    return render_template('reports.html')

# ============================================
# VITAL SIGNS API (WITH ALERT SYSTEM)
# ============================================

@app.route('/api/vitals/submit', methods=['POST'])
def submit_vitals():
    """Endpoint for Bluetooth bridge to submit vitals"""
    data = request.json
    
    # Find patient by device MAC
    patient = Patient.query.filter_by(device_mac=data.get('device_mac'), is_active=True).first()
    
    if not patient:
        return jsonify({'error': 'Patient not found'}), 404
    
    # Save vital reading
    reading = VitalReading(
        patient_id=patient.id,
        heart_rate=data.get('heart_rate'),
        blood_oxygen=data.get('blood_oxygen'),
        temperature=data.get('temperature'),
        systolic=data.get('systolic'),
        diastolic=data.get('diastolic'),
        device_name=data.get('device_name', 'Pulse Oximeter'),
        battery_level=data.get('battery_level')
    )
    db.session.add(reading)
    
    # Check for alerts using the alert system
    alerts_triggered = alert_system.check_vitals(
        patient,
        data.get('heart_rate'),
        data.get('blood_oxygen'),
        data.get('temperature'),
        data.get('battery_level')
    )
    
    # Save alerts to database
    for alert_data in alerts_triggered:
        alert = Alert(
            patient_id=patient.id,
            alert_type=alert_data['type'],
            title=alert_data['title'],
            message=alert_data['message'],
            vital_type=alert_data['vital'],
            value=alert_data['value'],
            threshold=alert_data['threshold']
        )
        db.session.add(alert)
    
    db.session.commit()
    
    # Generate WhatsApp alert URL for critical alerts
    whatsapp_url = None
    clinic = Clinic.query.get(patient.clinic_id)
    
    for alert_data in alerts_triggered:
        if alert_data['type'] == 'critical' and clinic and clinic.phone:
            whatsapp_url = alert_system.send_whatsapp_alert(clinic.phone, alert_data)
    
    return jsonify({
        'success': True,
        'reading_id': reading.id,
        'alerts_triggered': len(alerts_triggered),
        'whatsapp_alert_url': whatsapp_url
    })

@app.route('/api/patient/<int:patient_id>/vitals')
@login_required
def get_patient_vitals(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    limit = request.args.get('limit', 100, type=int)
    vitals = VitalReading.query.filter_by(patient_id=patient_id)\
             .order_by(VitalReading.timestamp.desc()).limit(limit).all()
    
    return jsonify([v.to_dict() for v in vitals])

@app.route('/api/patient/<int:patient_id>/vitals/range')
@login_required
def get_patient_vitals_range(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    days = request.args.get('days', 1, type=int)
    since = datetime.utcnow() - timedelta(days=days)
    
    vitals = VitalReading.query.filter_by(patient_id=patient_id)\
             .filter(VitalReading.timestamp >= since)\
             .order_by(VitalReading.timestamp.asc()).all()
    
    return jsonify([v.to_dict() for v in vitals])

@app.route('/api/patient/<int:patient_id>/latest')
@login_required
def get_latest_vitals(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    latest = VitalReading.query.filter_by(patient_id=patient_id)\
             .order_by(VitalReading.timestamp.desc()).first()
    
    return jsonify(latest.to_dict() if latest else None)

@app.route('/api/patient/<int:patient_id>/stats')
@login_required
def get_patient_stats(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    since = datetime.utcnow() - timedelta(hours=24)
    vitals = VitalReading.query.filter_by(patient_id=patient_id)\
             .filter(VitalReading.timestamp >= since).all()
    
    if not vitals:
        return jsonify({'error': 'No data'}), 404
    
    hr_values = [v.heart_rate for v in vitals if v.heart_rate]
    spo2_values = [v.blood_oxygen for v in vitals if v.blood_oxygen]
    temp_values = [v.temperature for v in vitals if v.temperature]
    
    stats = {
        'heart_rate': {
            'min': min(hr_values) if hr_values else None,
            'max': max(hr_values) if hr_values else None,
            'avg': sum(hr_values) // len(hr_values) if hr_values else None
        },
        'blood_oxygen': {
            'min': min(spo2_values) if spo2_values else None,
            'max': max(spo2_values) if spo2_values else None,
            'avg': sum(spo2_values) // len(spo2_values) if spo2_values else None
        },
        'temperature': {
            'min': min(temp_values) if temp_values else None,
            'max': max(temp_values) if temp_values else None,
            'avg': round(sum(temp_values) / len(temp_values), 1) if temp_values else None
        },
        'total_readings': len(vitals)
    }
    
    return jsonify(stats)

# ============================================
# ALERTS MANAGEMENT
# ============================================

@app.route('/alerts')
@login_required
def alerts_page():
    alerts = Alert.query.join(Patient).filter(
        Patient.clinic_id == current_user.id
    ).order_by(Alert.created_at.desc()).limit(50).all()
    
    return render_template('alerts.html', alerts=alerts)

@app.route('/api/alerts')
@login_required
def get_alerts():
    resolved = request.args.get('resolved', 'all')
    limit = request.args.get('limit', 50, type=int)
    
    query = Alert.query.join(Patient).filter(Patient.clinic_id == current_user.id)
    
    if resolved == 'false':
        query = query.filter(Alert.is_resolved == False)
    elif resolved == 'true':
        query = query.filter(Alert.is_resolved == True)
    
    alerts = query.order_by(Alert.created_at.desc()).limit(limit).all()
    
    return jsonify([{
        'id': a.id,
        'patient_name': a.patient.full_name,
        'alert_type': a.alert_type,
        'title': a.title,
        'message': a.message,
        'vital_type': a.vital_type,
        'value': a.value,
        'threshold': a.threshold,
        'created_at': a.created_at.isoformat(),
        'is_resolved': a.is_resolved
    } for a in alerts])

@app.route('/api/alerts/<int:alert_id>/resolve', methods=['POST'])
@login_required
def resolve_alert(alert_id):
    alert = Alert.query.get_or_404(alert_id)
    patient = Patient.query.get(alert.patient_id)
    
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    alert.is_resolved = True
    alert.resolved_at = datetime.utcnow()
    alert.resolved_by = current_user.clinic_name
    db.session.commit()
    
    SecurityManager.log_security_event('ALERT_RESOLVED', current_user.id, f'Alert {alert_id} resolved')
    
    return jsonify({'success': True})

@app.route('/api/alerts/<int:alert_id>/delete', methods=['DELETE'])
@login_required
def delete_alert(alert_id):
    """Permanently delete an alert"""
    alert = Alert.query.get_or_404(alert_id)
    patient = Patient.query.get(alert.patient_id)
    
    # Security check
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    # Only allow deletion of RESOLVED alerts
    if not alert.is_resolved:
        return jsonify({'error': 'Cannot delete unresolved alert. Resolve it first.'}), 400
    
    db.session.delete(alert)
    db.session.commit()
    
    SecurityManager.log_security_event('ALERT_DELETED', current_user.id, 
                                       f'Alert {alert_id} deleted for patient {patient.full_name}')
    
    return jsonify({'success': True, 'message': 'Alert deleted permanently'})

@app.route('/api/alerts/delete-all-resolved', methods=['DELETE'])
@login_required
def delete_all_resolved_alerts():
    """Delete all resolved alerts for the clinic"""
    data = request.json or {}
    patient_id = data.get('patient_id')
    
    query = Alert.query.join(Patient).filter(
        Patient.clinic_id == current_user.id,
        Alert.is_resolved == True
    )
    
    if patient_id:
        query = query.filter(Alert.patient_id == patient_id)
    
    alerts = query.all()
    count = len(alerts)
    
    for alert in alerts:
        db.session.delete(alert)
    
    db.session.commit()
    
    SecurityManager.log_security_event('BULK_ALERT_DELETE', current_user.id, 
                                       f'Deleted {count} resolved alerts')
    
    return jsonify({'success': True, 'deleted_count': count})

@app.route('/api/alerts/resolve-all', methods=['POST'])
@login_required
def resolve_all_alerts():
    data = request.json
    patient_id = data.get('patient_id')
    
    query = Alert.query.join(Patient).filter(
        Patient.clinic_id == current_user.id,
        Alert.is_resolved == False
    )
    
    if patient_id:
        query = query.filter(Alert.patient_id == patient_id)
    
    alerts = query.all()
    for alert in alerts:
        alert.is_resolved = True
        alert.resolved_at = datetime.utcnow()
        alert.resolved_by = current_user.clinic_name
    
    db.session.commit()
    
    return jsonify({'success': True, 'resolved_count': len(alerts)})

# ============================================
# BLUETOOTH DEVICE MANAGEMENT
# ============================================

@app.route('/api/devices', methods=['GET'])
@login_required
def get_devices():
    devices = BluetoothDevice.query.filter_by(clinic_id=current_user.id).all()
    return jsonify([{
        'id': d.id,
        'device_name': d.device_name,
        'device_type': d.device_type,
        'mac_address': d.mac_address,
        'is_active': d.is_active,
        'last_seen': d.last_seen.isoformat() if d.last_seen else None,
        'battery_level': d.battery_level
    } for d in devices])

@app.route('/api/devices', methods=['POST'])
@login_required
def register_device():
    data = request.json
    
    device = BluetoothDevice(
        clinic_id=current_user.id,
        device_name=data.get('device_name'),
        device_type=data.get('device_type', 'pulse_oximeter'),
        mac_address=data.get('mac_address')
    )
    db.session.add(device)
    db.session.commit()
    
    return jsonify({'success': True, 'device_id': device.id})

@app.route('/api/devices/<int:device_id>/seen', methods=['POST'])
@login_required
def update_device_seen(device_id):
    device = BluetoothDevice.query.get_or_404(device_id)
    if device.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    device.last_seen = datetime.utcnow()
    if data.get('battery_level'):
        device.battery_level = data['battery_level']
    
    db.session.commit()
    return jsonify({'success': True})

# ============================================
# EXPORT & REPORTS
# ============================================

@app.route('/api/patient/<int:patient_id>/export')
@login_required
def export_patient_data(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.clinic_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    vitals = VitalReading.query.filter_by(patient_id=patient_id)\
             .order_by(VitalReading.timestamp.desc()).all()
    
    csv_data = "Timestamp,Heart Rate (BPM),SpO2 (%),Temperature (°C),Systolic,Diastolic,Battery\n"
    
    for v in vitals:
        csv_data += f"{v.timestamp.isoformat()},{v.heart_rate or ''},{v.blood_oxygen or ''},{v.temperature or ''},{v.systolic or ''},{v.diastolic or ''},{v.battery_level or ''}\n"
    
    from io import BytesIO
    return send_file(
        BytesIO(csv_data.encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{patient.full_name}_vitals.csv'
    )

# ============================================
# MAIN ENTRY POINT
# ============================================

if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════╗
║                                              ║
║   ❤️  PULSE MALAWI                           ║
║   🏥 Remote Patient Monitoring               ║
║   🇲🇼 Saving lives in rural Malawi           ║
║                                              ║
║   📍 http://localhost:5000                   ║
║   👤 Default: pulse_clinic / pulse123        ║
║                                              ║
║   Features:                                  ║
║   • Patient Management                       ║
║   • Real-time Vital Signs                    ║
║   • Emergency Alerts (WhatsApp)              ║
║   • Bluetooth Device Integration             ║
║   • 24-Hour Trend Charts                     ║
║   • CSV Data Export                          ║
║   • Doctor Clinical Notes (CRUD)             ║
║                                              ║
║   Made with ❤️ in Malawi                     ║
║                                              ║
╚══════════════════════════════════════════════╝
    """)
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)