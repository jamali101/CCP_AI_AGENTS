import os
import sqlite3
import bcrypt
import secrets
import datetime

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(PROJECT_ROOT, "data")
DB_PATH = os.path.join(DB_DIR, "users.db")

def init_db():
    """Initialise users and sessions tables in SQLite."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        password_hash TEXT NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Create sessions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY,
        email TEXT NOT NULL,
        expires_at TIMESTAMP NOT NULL,
        FOREIGN KEY(email) REFERENCES users(email) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

def create_user(email, password, first_name, last_name):
    """
    Hash the password using bcrypt and save user credentials.
    Returns (success, message).
    """
    email_clean = email.lower().strip()
    if not email_clean or "@" not in email_clean or "." not in email_clean:
        return False, "Invalid email address format."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if not first_name.strip() or not last_name.strip():
        return False, "First name and last name are required."

    # Generate salted bcrypt hash
    salt = bcrypt.gensalt()
    pw_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (email, password_hash, first_name, last_name) VALUES (?, ?, ?, ?)",
            (email_clean, pw_hash, first_name.strip(), last_name.strip())
        )
        conn.commit()
        return True, "User registered successfully."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    except Exception as e:
        return False, f"Database error: {e}"
    finally:
        conn.close()

def verify_user(email, password):
    """
    Validate user credentials by comparing password against stored bcrypt hash.
    Returns (success, message, user_info).
    """
    email_clean = email.lower().strip()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT password_hash, first_name, last_name FROM users WHERE email = ?",
        (email_clean,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return False, "Invalid email or password.", None

    password_hash = row[0]
    # Check password hash matches
    if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
        user_info = {
            "email": email_clean,
            "first_name": row[1],
            "last_name": row[2]
        }
        return True, "Authentication successful.", user_info
    
    return False, "Invalid email or password.", None

def create_session(email):
    """Create and persist a secure random hex session token valid for 7 days."""
    email_clean = email.lower().strip()
    token = secrets.token_hex(32)
    # Expire in 7 days
    expires_at = datetime.datetime.now() + datetime.timedelta(days=7)
    expires_str = expires_at.strftime('%Y-%m-%d %H:%M:%S')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO sessions (token, email, expires_at) VALUES (?, ?, ?)",
            (token, email_clean, expires_str)
        )
        conn.commit()
        return token
    finally:
        conn.close()

def verify_session(token):
    """
    Verify if session token is valid and not expired.
    Returns email if valid, else None.
    """
    if not token:
        return None
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT email, expires_at FROM sessions WHERE token = ?",
        (token,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    email, expires_str = row
    expires_at = datetime.datetime.strptime(expires_str, '%Y-%m-%d %H:%M:%S')
    
    if datetime.datetime.now() > expires_at:
        delete_session(token)
        return None
        
    return email

def delete_session(token):
    """Delete a session token on logout."""
    if not token:
        return
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    conn.close()
