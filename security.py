# ============================================
# SECURITY MODULE - Password & Authentication Security
# For Pulse Malawi - Remote Patient Monitoring
# ============================================

import re
import secrets
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from collections import defaultdict
import time

class SecurityManager:
    """Handle all security-related operations"""
    
    MIN_PASSWORD_LENGTH = 8
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_NUMBERS = True
    REQUIRE_SPECIAL = True
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_DURATION_MINUTES = 15
    SESSION_TIMEOUT_MINUTES = 60
    PASSWORD_EXPIRY_DAYS = 90
    
    @classmethod
    def validate_password_strength(cls, password):
        errors = []
        if len(password) < cls.MIN_PASSWORD_LENGTH:
            errors.append(f"At least {cls.MIN_PASSWORD_LENGTH} characters")
        if cls.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
            errors.append("At least one uppercase letter")
        if cls.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
            errors.append("At least one lowercase letter")
        if cls.REQUIRE_NUMBERS and not re.search(r'\d', password):
            errors.append("At least one number")
        if cls.REQUIRE_SPECIAL and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("At least one special character")
        if errors:
            return False, f"Password must contain: {', '.join(errors)}"
        return True, "Password is strong"
    
    @classmethod
    def hash_password(cls, password):
        return generate_password_hash(password, method='pbkdf2:sha256:260000')
    
    @classmethod
    def verify_password(cls, password_hash, password):
        return check_password_hash(password_hash, password)
    
    @classmethod
    def check_account_locked(cls, user):
        if hasattr(user, 'locked_until') and user.locked_until and user.locked_until > datetime.utcnow():
            minutes_left = (user.locked_until - datetime.utcnow()).seconds // 60
            return True, f"Account locked. Try again in {minutes_left} minutes"
        return False, None
    
    @classmethod
    def record_failed_attempt(cls, user):
        if not hasattr(user, 'failed_login_attempts'):
            return False, "Invalid credentials"
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= cls.MAX_FAILED_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(minutes=cls.LOCKOUT_DURATION_MINUTES)
            user.failed_login_attempts = 0
            return True, f"Account locked for {cls.LOCKOUT_DURATION_MINUTES} minutes"
        return False, f"{cls.MAX_FAILED_ATTEMPTS - user.failed_login_attempts} attempts remaining"
    
    @classmethod
    def reset_failed_attempts(cls, user):
        if hasattr(user, 'failed_login_attempts'):
            user.failed_login_attempts = 0
        if hasattr(user, 'locked_until'):
            user.locked_until = None
    
    @classmethod
    def sanitize_input(cls, input_string):
        if not input_string:
            return ""
        return re.sub(r'[<>\'";]', '', input_string).strip()
    
    @classmethod
    def validate_username(cls, username):
        if len(username) < 3:
            return False, "Username must be at least 3 characters"
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, "Username can only contain letters, numbers, and underscores"
        return True, "Username valid"
    
    @classmethod
    def log_security_event(cls, event_type, user_id, details):
        timestamp = datetime.utcnow().isoformat()
        log_entry = f"[{timestamp}] {event_type} | User:{user_id} | {details}\n"
        try:
            with open('security_audit.log', 'a') as f:
                f.write(log_entry)
        except:
            pass

class RateLimiter:
    def __init__(self, max_requests=5, window_seconds=60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)
    
    def is_allowed(self, identifier):
        now = time.time()
        window_start = now - self.window_seconds
        self.requests[identifier] = [t for t in self.requests[identifier] if t > window_start]
        if len(self.requests[identifier]) >= self.max_requests:
            return False
        self.requests[identifier].append(now)
        return True

rate_limiter = RateLimiter(max_requests=5, window_seconds=60)
