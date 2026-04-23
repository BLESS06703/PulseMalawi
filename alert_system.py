# ============================================
# PULSE MALAWI - Alert System
# SMS, WhatsApp, and Emergency Alerts
# ============================================

from datetime import datetime
from urllib.parse import quote
import requests

class AlertSystem:
    """Handle emergency alerts via SMS and WhatsApp"""
    
    def __init__(self):
        self.sms_enabled = False  # Set to True when you have API keys
        self.whatsapp_enabled = True  # Free via wa.me links
        
        # SMS API Configuration (Africa's Talking / Twilio)
        self.sms_api_key = None
        self.sms_username = None
        self.sms_sender_id = "PULSE-MALAWI"
        self.sms_provider = None
    
    def check_vitals(self, patient, heart_rate, oxygen, temperature, battery=None):
        """Check if vitals are outside safe ranges"""
        alerts = []
        
        # Check heart rate
        if heart_rate:
            if heart_rate < patient.min_heart_rate:
                alert_type = 'critical' if heart_rate < 50 else 'warning'
                alerts.append({
                    'type': alert_type,
                    'vital': 'heart_rate',
                    'title': '⚠️ Low Heart Rate',
                    'message': f'{patient.full_name} has low heart rate: {heart_rate} BPM (Normal: {patient.min_heart_rate}-{patient.max_heart_rate})',
                    'value': heart_rate,
                    'threshold': patient.min_heart_rate
                })
            elif heart_rate > patient.max_heart_rate:
                alert_type = 'critical' if heart_rate > 120 else 'warning'
                alerts.append({
                    'type': alert_type,
                    'vital': 'heart_rate',
                    'title': '⚠️ High Heart Rate',
                    'message': f'{patient.full_name} has high heart rate: {heart_rate} BPM (Normal: {patient.min_heart_rate}-{patient.max_heart_rate})',
                    'value': heart_rate,
                    'threshold': patient.max_heart_rate
                })
        
        # Check oxygen
        if oxygen:
            if oxygen < patient.min_oxygen:
                alert_type = 'critical' if oxygen < 90 else 'warning'
                alerts.append({
                    'type': alert_type,
                    'vital': 'oxygen',
                    'title': '⚠️ Low Oxygen Saturation',
                    'message': f'{patient.full_name} has low SpO2: {oxygen}% (Minimum: {patient.min_oxygen}%)',
                    'value': oxygen,
                    'threshold': patient.min_oxygen
                })
        
        # Check temperature
        if temperature:
            if temperature > patient.max_temperature:
                alert_type = 'critical' if temperature > 39 else 'warning'
                alerts.append({
                    'type': alert_type,
                    'vital': 'temperature',
                    'title': '🌡️ Fever Detected',
                    'message': f'{patient.full_name} has fever: {temperature}°C (Normal max: {patient.max_temperature}°C)',
                    'value': temperature,
                    'threshold': patient.max_temperature
                })
        
        # Check battery
        if battery:
            if battery < 5:
                alerts.append({
                    'type': 'critical',
                    'vital': 'battery',
                    'title': '🔋 Critical Battery',
                    'message': f'{patient.full_name}\'s device battery is critically low: {battery}%',
                    'value': battery,
                    'threshold': 5
                })
            elif battery < 15:
                alerts.append({
                    'type': 'warning',
                    'vital': 'battery',
                    'title': '🔋 Low Battery',
                    'message': f'{patient.full_name}\'s device battery is low: {battery}%',
                    'value': battery,
                    'threshold': 15
                })
        
        return alerts
    
    def send_whatsapp_alert(self, phone_number, alert):
        """Generate WhatsApp share link for alert"""
        if not phone_number:
            return None
        
        message = f"🚨 *PULSE MALAWI ALERT*\n\n"
        message += f"*{alert['title']}*\n"
        message += f"{alert['message']}\n\n"
        message += f"📍 Patient requires attention!\n"
        message += f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        message += f"---\n_Pulse Malawi - Saving Lives_"
        
        # Clean phone number
        clean_phone = phone_number.replace('+', '').replace(' ', '').replace('-', '')
        whatsapp_url = f"https://wa.me/{clean_phone}?text={quote(message)}"
        
        return whatsapp_url
    
    def configure_sms(self, username, api_key, sender_id='PULSE-MALAWI'):
        """Configure Africa's Talking SMS"""
        self.sms_enabled = True
        self.sms_username = username
        self.sms_api_key = api_key
        self.sms_sender_id = sender_id
        self.sms_provider = 'africastalking'
        print(f"✅ SMS configured with Africa's Talking")
    
    def send_sms_alert(self, phone_number, message):
        """Send SMS via Africa's Talking"""
        if not self.sms_enabled or not self.sms_api_key:
            print("⚠️ SMS not configured")
            return None
        
        try:
            import africastalking
            africastalking.initialize(username=self.sms_username, api_key=self.sms_api_key)
            sms = africastalking.SMS
            
            # Format phone number (add +265 if missing)
            if not phone_number.startswith('+'):
                if phone_number.startswith('0'):
                    phone_number = '+265' + phone_number[1:]
                else:
                    phone_number = '+265' + phone_number
            
            response = sms.send(message, [phone_number], self.sms_sender_id)
            return response
        except ImportError:
            print("⚠️ Africa's Talking SDK not installed. Run: pip install africastalking")
            return None
        except Exception as e:
            print(f"SMS error: {e}")
            return None
    
    def generate_emergency_message(self, patient, alert):
        """Generate message for patient's emergency contact"""
        message = f"🏥 PULSE MALAWI EMERGENCY\n\n"
        message += f"{patient.full_name} needs medical attention.\n"
        message += f"{alert['message']}\n\n"
        message += f"Please contact the clinic immediately."
        return message
    
    def send_bulk_alert(self, clinic_phone, patients_with_alerts):
        """Send summary alert for multiple patients"""
        if not patients_with_alerts:
            return None
        
        message = f"📊 *PULSE MALAWI - PATIENT SUMMARY*\n\n"
        message += f"*{len(patients_with_alerts)} patient(s) need attention:*\n\n"
        
        for p in patients_with_alerts[:5]:  # Limit to 5
            message += f"• {p['name']}: {p['issue']}\n"
        
        if len(patients_with_alerts) > 5:
            message += f"\n_...and {len(patients_with_alerts) - 5} more_"
        
        message += f"\n\n🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        clean_phone = clinic_phone.replace('+', '').replace(' ', '')
        whatsapp_url = f"https://wa.me/{clean_phone}?text={quote(message)}"
        
        return whatsapp_url
    
    def test_alert(self, phone_number):
        """Send a test alert"""
        test_alert = {
            'type': 'info',
            'title': '✅ Test Alert',
            'message': 'This is a test alert from Pulse Malawi. Your alert system is working correctly!',
            'value': 'N/A',
            'threshold': 'N/A'
        }
        return self.send_whatsapp_alert(phone_number, test_alert)


# ============================================
# HELPER FUNCTIONS
# ============================================

def format_alert_message(patient_name, vital_type, value, threshold, unit=''):
    """Format a human-readable alert message"""
    messages = {
        'heart_rate': f'Heart rate is {value} BPM (normal: {threshold})',
        'oxygen': f'Oxygen saturation is {value}% (minimum: {threshold}%)',
        'temperature': f'Temperature is {value}°C (maximum: {threshold}°C)',
        'battery': f'Device battery is at {value}% (minimum: {threshold}%)'
    }
    
    return messages.get(vital_type, f'{vital_type}: {value} (threshold: {threshold})')


def get_alert_priority(alert_type):
    """Get numeric priority for sorting alerts"""
    priorities = {
        'critical': 0,
        'warning': 1,
        'info': 2
    }
    return priorities.get(alert_type, 3)


def should_notify_clinic(alert_type, clinic_notification_preference='all'):
    """Check if clinic should be notified based on preferences"""
    if clinic_notification_preference == 'all':
        return True
    elif clinic_notification_preference == 'critical_only':
        return alert_type == 'critical'
    elif clinic_notification_preference == 'none':
        return False
    return True