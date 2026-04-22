# src/constants.py
# Centralized constants — eliminates magic strings across the codebase

# ─── USER ROLES ──────────────────────────────────────────────────
ROLE_ADMIN     = "admin"
ROLE_DOCTOR    = "doctor"
ROLE_ASSISTANT = "assistant"

# ─── DR CLASSIFICATION ───────────────────────────────────────────
DR_LABELS      = ["No DR", "Mild", "Moderate", "Severe", "Proliferative"]
DR_FULL_LABELS = ["No DR", "Mild DR", "Moderate DR", "Severe DR", "Proliferative DR"]
DR_RISK_LEVELS = ["Healthy", "Low Risk", "Moderate Risk", "High Risk", "Critical"]

GRADE_COLORS   = {
    0: "green",
    1: "blue",
    2: "orange",
    3: "red",
    4: "red",
}
GRADE_PDF_RGB  = {
    0: (0,   128,  0),
    1: (52,  152, 219),
    2: (204, 102,   0),
    3: (180,  40,  20),
    4: (120,  20,  10),
}

# ─── PATIENT ─────────────────────────────────────────────────────
BLOOD_GROUPS    = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
GENDER_OPTIONS  = ["Male", "Female", "Other", "Prefer not to say"]

# ─── NAVIGATION LABELS ───────────────────────────────────────────
NAV_PATIENTS       = "📂 Patients"
NAV_ADD_PATIENT    = "➕ Add Patient"
NAV_HISTORY        = "📜 History"
NAV_PROGRESSION    = "📈 Progression"
NAV_AI             = "🩺 AI Diagnosis"
NAV_ASSISTANTS     = "👥 Assistants"
NAV_OVERVIEW       = "📊 System Overview"
NAV_MANAGE_DOCTORS = "👨‍⚕️ Manage Doctors"

# ─── STORAGE PATHS ───────────────────────────────────────────────
STORAGE_ROOT              = "storage"
STORAGE_REPORTS           = "storage/reports"
STORAGE_PROFILES_DOCTOR   = "storage/profiles/doctor"
STORAGE_PROFILES_ASSISTANT= "storage/profiles/assistant"
STORAGE_PROFILES_PATIENT  = "storage/profiles/patient"
STORAGE_FUNDUS            = "storage/fundus_images"
