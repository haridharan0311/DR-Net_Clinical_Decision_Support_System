import sqlite3
import hashlib
import logging
from datetime import datetime
from .database_mgr import run_query, DB_PATH

log = logging.getLogger(__name__)

def get_next_sequence(counter_key):
    """Atomic increment for RRRR generation"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT last_value FROM Counters WHERE key=?", (counter_key,))
    row = c.fetchone()
    if row:
        next_val = row[0] + 1
        c.execute("UPDATE Counters SET last_value=? WHERE key=?", (next_val, counter_key))
    else:
        next_val = 1
        c.execute("INSERT INTO Counters VALUES (?,?)", (counter_key, next_val))
    conn.commit()
    conn.close()
    return f"{next_val:04d}"

def generate_custom_id(role, creator_id=None, patient_id=None):
    today = datetime.now().strftime("%y%m%d")

    if role == 'doctor':
        # DOC-YYMMDD-RRRR
        key = f"DOC-{today}"
        seq = get_next_sequence(key)
        return f"{key}-{seq}"

    elif role == 'assistant':
        # ASS-(DOC_RRRR)-YYMMDD-RRRR
        doc_r = creator_id.split('-')[-1]
        key = f"ASS-{doc_r}-{today}"
        seq = get_next_sequence(key)
        return f"{key}-{seq}"

    elif role == 'patient':
        # PAT-(DOC_RRRR)-YYMMDD-RRRR
        doc_r = creator_id.split('-')[-1]
        key = f"PAT-{doc_r}-{today}"
        seq = get_next_sequence(key)
        return f"{key}-{seq}"

    elif role == 'prediction':
        doc_r = creator_id.split('-')[-1]
        pat_r = patient_id.split('-')[-1]
        key = f"PRE-{doc_r}-{pat_r}-{today}"
        seq = get_next_sequence(key)
        return f"{key}-{seq}"

def verify_login(user_id, password):
    """Login using ID instead of Username"""
    if not password:
        return None
    pwd_hash = hashlib.sha256(password.encode()).hexdigest()
    # QUERY BY ID ONLY
    user = run_query("SELECT * FROM Users WHERE id=? AND password_hash=?",
                     (user_id, pwd_hash), fetch="one")
    if user:
        return dict(user)
    return None

def register_user_db(id, password, role, name, email, phone, spec, qual, lic, addr, creator_id, profile_img):
    """Extended registration"""
    pwd_hash = hashlib.sha256(password.encode()).hexdigest()
    # Username column is kept for legacy compatibility but not primary anymore
    username = name.split(" ")[0].lower() + id[-4:]

    run_query("INSERT INTO Users VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (id, username, pwd_hash, role, name, email, phone, spec, qual, lic, addr, creator_id, profile_img, str(datetime.now())))
