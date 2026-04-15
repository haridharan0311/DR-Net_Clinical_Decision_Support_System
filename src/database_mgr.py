import sqlite3
import hashlib
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DB_FOLDER = os.path.join(ROOT_DIR, "database")
DB_PATH = os.path.join(DB_FOLDER, "dr_system.db")

def init_db():
    if not os.path.exists(DB_FOLDER): os.makedirs(DB_FOLDER)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # USERS (Doctors, Assistants, Admin)
    c.execute('''CREATE TABLE IF NOT EXISTS Users (
        id TEXT PRIMARY KEY,
        username TEXT, password_hash TEXT, role TEXT,
        full_name TEXT, email TEXT, phone TEXT,
        specialization TEXT, qualification TEXT, license_id TEXT, address TEXT,
        creator_id TEXT, profile_image TEXT, created_at TEXT
    )''')

    # PATIENTS
    c.execute('''CREATE TABLE IF NOT EXISTS Patients (
        id TEXT PRIMARY KEY,
        full_name TEXT, dob TEXT, gender TEXT, phone TEXT,
        blood_group TEXT, diabetes_history TEXT, emergency_contact TEXT, address TEXT,
        assigned_doctor_id TEXT, creator_id TEXT, profile_image TEXT, created_at TEXT
    )''')

    # PREDICTIONS
    c.execute('''CREATE TABLE IF NOT EXISTS Predictions (
        id TEXT PRIMARY KEY,
        patient_id TEXT, doctor_id TEXT, performed_by TEXT,
        image_path TEXT, grade INTEGER, label TEXT, confidence REAL,
        report_path TEXT, created_at TEXT
    )''')

    # COUNTERS
    c.execute('''CREATE TABLE IF NOT EXISTS Counters (key TEXT PRIMARY KEY, last_value INTEGER)''')

    # DEFAULT ADMIN
    try:
        admin_pass = hashlib.sha256("admin123".encode()).hexdigest()
        c.execute("INSERT OR IGNORE INTO Users (id, username, password_hash, role, full_name, created_at) VALUES (?,?,?,?,?,?)",
                  ("ADM-SYSTEM-001", "admin", admin_pass, "admin", "System Administrator", str(datetime.now())))
        conn.commit()
    except: pass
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

def update_record(table, id_val, updates):
    if not updates: return
    q = f"UPDATE {table} SET " + ", ".join([f"{k}=?" for k in updates.keys()]) + " WHERE id=?"
    run_query(q, list(updates.values()) + [id_val])

def delete_record(table, id_val):
    run_query(f"DELETE FROM {table} WHERE id=?", (id_val,))
