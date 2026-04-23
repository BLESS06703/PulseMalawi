cd ~/pulse-malawi
cat > README.md << 'EOF'
# 🫀 Pulse Malawi - Remote Patient Monitoring Platform

![Pulse Malawi](https://img.shields.io/badge/Pulse-Malawi-ff4757)
![Flask](https://img.shields.io/badge/Flask-3.0-003153)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![SQLite](https://img.shields.io/badge/SQLite-Database-green)
![License](https://img.shields.io/badge/License-Proprietary-red)

**Saving lives in rural Malawi through remote patient monitoring.** 🇲🇼

---

## 📋 What is Pulse Malawi?

Pulse Malawi is a mobile-first remote patient monitoring platform that allows rural clinics to track patients' vital signs (heart rate, blood oxygen, temperature) using Bluetooth health devices. When vitals go outside safe ranges, the system sends emergency alerts via WhatsApp and SMS.

**Built entirely on an Android phone using Termux!** 📱

---

## 🏥 Key Features

| Feature | Description |
|---------|-------------|
| 👤 **Patient Management** | Register and track multiple patients per clinic |
| 🫀 **Real-time Vitals** | Monitor heart rate, SpO2, and temperature |
| 📊 **Zoomable Charts** | ApexCharts with danger zone annotations |
| 🚨 **Emergency Alerts** | WhatsApp + SMS notifications for critical conditions |
| 📝 **Clinical Notes** | Add/edit/delete doctor notes on patient records |
| 🔋 **Battery Monitoring** | Track device battery levels |
| 📤 **CSV Export** | Download patient data for analysis |
| 🔐 **Secure Auth** | Password hashing with PBKDF2-SHA256 |
| 📱 **Mobile-First** | Designed for Android phones in rural clinics |

---

## 🎯 Alert Thresholds

| Vital Sign | Normal | Warning | Critical |
|------------|--------|---------|----------|
| Heart Rate | 60-100 BPM | <60 or >100 | <50 or >120 |
| SpO2 | ≥95% | <95% | <90% |
| Temperature | ≤37.5°C | >37.5°C | >39°C |
| Battery | >15% | <15% | <5% |

---

## 🛠️ Tech Stack

| Technology | Purpose |
|------------|---------|
| **Flask** | Backend web framework |
| **SQLAlchemy** | Database ORM |
| **SQLite** | Database (runs on phone) |
| **ApexCharts** | Interactive medical charts |
| **Font Awesome 6** | Icons |
| **BT/TCP Bridge** | Bluetooth device connection |
| **Africa's Talking** | SMS alerts (optional) |
| **Cloudflare Tunnel** | Global remote access |

---

## 📁 Project Structure
