import sqlite3
import hashlib
import os
import logging
from datetime import datetime

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DB_FOLDER = os.path.join(ROOT_DIR, "database")
DB_PATH = os.path.join(DB_FOLDER, "dr_system.db")

def init_db():
    if not os.path.exists(DB_FOLDER): os.makedirs(DB_FOLDER)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")   # Better concurrent read performance
    conn.execute("PRAGMA foreign_keys=ON")
    c = conn.cursor()

    # USERS (Doctors, Assistants, Admin)
    c.execute('''CREATE TABLE IF NOT EXISTS Users (
        id TEXT PRIMARY KEY,
        username TEXT, password_hash TEXT, role TEXT,
        full_name TEXT, email TEXT, phone TEXT,
        specialization TEXT, qualification TEXT, license_id TEXT, address TEXT,
        creator_id TEXT, profile_image TEXT, created_at TEXT
    )''')

    # PATIENTS — includes gender column
    c.execute('''CREATE TABLE IF NOT EXISTS Patients (
        id TEXT PRIMARY KEY,
        full_name TEXT, dob TEXT, gender TEXT, phone TEXT,
        blood_group TEXT, diabetes_history TEXT, emergency_contact TEXT, address TEXT,
        assigned_doctor_id TEXT, creator_id TEXT, profile_image TEXT, created_at TEXT
    )''')

    # Safe migration: add gender column if it doesn't already exist
    try:
        c.execute("ALTER TABLE Patients ADD COLUMN gender TEXT DEFAULT 'Not specified'")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # Column already exists — expected on subsequent runs

    # PREDICTIONS
    c.execute('''CREATE TABLE IF NOT EXISTS Predictions (
        id TEXT PRIMARY KEY,
        patient_id TEXT, doctor_id TEXT, performed_by TEXT,
        image_path TEXT, grade INTEGER, label TEXT, confidence REAL,
        report_path TEXT, created_at TEXT,
        doctor_notes TEXT
    )''')

    # Safe migration for doctor_notes
    try:
        c.execute("ALTER TABLE Predictions ADD COLUMN doctor_notes TEXT")
        conn.commit()
    except sqlite3.OperationalError:
        pass

    # COUNTERS
    c.execute('''CREATE TABLE IF NOT EXISTS Counters (key TEXT PRIMARY KEY, last_value INTEGER)''')

    # DEFAULT ADMIN — password sourced from env var, falls back to a strong default
    try:
        raw_pass = os.environ.get("DR_ADMIN_PASSWORD", "admin123")
        admin_pass = hashlib.sha256(raw_pass.encode()).hexdigest()
        c.execute(
            "INSERT OR IGNORE INTO Users (id, username, password_hash, role, full_name, created_at) VALUES (?,?,?,?,?,?)",
            ("ADM-SYSTEM-001", "admin", admin_pass, "admin", "System Administrator", str(datetime.now()))
        )
        conn.commit()
    except Exception as exc:
        log.error("init_db: failed to seed admin account: %s", exc)
    conn.close()

def run_query(query, params=(), fetch=None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(query, params)
    data = c.fetchone() if fetch == "one" else c.fetchall() if fetch == "all" else None
    if not fetch: conn.commit()
    conn.close()
    return data

# Columns that are safe to update per table (prevents accidental injection via column names)
_ALLOWED_COLUMNS = {
    "Users":    {"full_name", "email", "phone", "specialization", "qualification",
                 "address", "profile_image", "password_hash"},
    "Patients": {"full_name", "dob", "gender", "phone", "blood_group", "diabetes_history",
                 "emergency_contact", "address", "profile_image"},
}

def update_record(table, id_val, updates):
    """Update a record, whitelisting column names and auto-hashing plain passwords."""
    if not updates:
        return

    # Auto-hash any plain-text password provided under key 'password'
    if "password" in updates:
        raw = updates.pop("password")
        updates["password_hash"] = hashlib.sha256(raw.encode()).hexdigest()

    # Whitelist columns if the table has a known set
    allowed = _ALLOWED_COLUMNS.get(table)
    if allowed:
        bad = set(updates) - allowed
        if bad:
            log.warning("update_record: ignoring unknown columns for %s: %s", table, bad)
            updates = {k: v for k, v in updates.items() if k in allowed}

    if not updates:
        return

    q = f"UPDATE {table} SET " + ", ".join([f"{k}=?" for k in updates]) + " WHERE id=?"
    run_query(q, list(updates.values()) + [id_val])

def delete_record(table, id_val):
    run_query(f"DELETE FROM {table} WHERE id=?", (id_val,))
