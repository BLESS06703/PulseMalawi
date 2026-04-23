import socket
import json
import time
import threading
from datetime import datetime

class BluetoothBridgeHandler:
    """Handle Bluetooth health devices via TCP bridge"""
    
    def __init__(self, host='127.0.0.1', port=35000):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.device_buffer = {}
        
    def connect(self):
        """Connect to BT/TCP Bridge"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            self.socket.connect((self.host, self.port))
            self.connected = True
            print(f"✅ Connected to Bluetooth bridge on {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Bridge connection failed: {e}")
            self.connected = False
            return False
    
    def scan_devices(self):
        """Scan for nearby Bluetooth health devices"""
        if not self.connected:
            return []
        
        devices = []
        try:
            # Send AT command to initiate scan
            self.socket.send(b'AT+DISC\r\n')
            time.sleep(3)
            
            # Read response
            response = self.socket.recv(4096).decode('utf-8', errors='ignore')
            
            # Parse device info (simplified - actual parsing depends on bridge)
            for line in response.split('\n'):
                if 'Device' in line or 'MAC' in line:
                    devices.append({'raw': line.strip()})
                    
        except Exception as e:
            print(f"Scan error: {e}")
            
        return devices
    
    def connect_device(self, mac_address):
        """Connect to specific device by MAC address"""
        if not self.connected:
            return False
        
        try:
            cmd = f'AT+CONNECT={mac_address}\r\n'
            self.socket.send(cmd.encode())
            time.sleep(2)
            response = self.socket.recv(1024).decode('utf-8', errors='ignore')
            return 'OK' in response or 'Connected' in response
        except:
            return False
    
    def read_vitals(self, device_type='auto'):
        """Read vital signs from connected device"""
        if not self.connected:
            return None
        
        vitals = {
            'timestamp': datetime.utcnow().isoformat(),
            'heart_rate': None,
            'blood_oxygen': None,
            'temperature': None,
            'systolic': None,
            'diastolic': None,
            'battery_level': None
        }
        
        try:
            # Send read command (depends on device protocol)
            self.socket.send(b'AT+READ\r\n')
            time.sleep(1)
            response = self.socket.recv(1024).decode('utf-8', errors='ignore')
            
            # Parse response (this is device-specific - adjust based on your hardware)
            # Example format: "HR:72,SPO2:98,TEMP:36.6"
            for part in response.split(','):
                if 'HR:' in part:
                    vitals['heart_rate'] = int(part.split(':')[1])
                elif 'SPO2:' in part:
                    vitals['blood_oxygen'] = int(part.split(':')[1])
                elif 'TEMP:' in part:
                    vitals['temperature'] = float(part.split(':')[1])
                elif 'BAT:' in part:
                    vitals['battery_level'] = int(part.split(':')[1])
                    
        except Exception as e:
            print(f"Read error: {e}")
            
        return vitals
    
    def disconnect(self):
        """Disconnect from bridge"""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        self.connected = False