# 🏥 DR-Net: Clinical Decision Support System (CDSS)
### Diabetic Retinopathy Detection using Hybrid Deep Learning & Explainable AI

**DR-Net** is a state-of-the-art, full-stack medical web application designed to assist ophthalmologists in diagnosing Diabetic Retinopathy (DR) with clinical-grade transparency. It combines a **Swin Transformer** (for global retinal features) with a **Graph Neural Network** (for local lesion topology) to deliver **Explainable AI (XAI)** diagnostics that build clinician trust.

---

## 🎯 Project Overview

### **Purpose**
DR-Net automates diabetic retinopathy screening in clinical settings by:
- Analyzing fundus images with a hybrid deep learning model (LGMaeDRNet)
- Providing 5-stage severity grading (0=No DR → 4=Proliferative DR)
- Generating medical-grade explanatory visuals to justify predictions
- Maintaining complete audit trails and PDF reports for clinical records

### **Target Users**
- 👨‍⚕️ **Ophthalmologists & Retina Specialists:** Perform AI-assisted diagnosis with clinical confidence
- 👩‍💼 **Clinic Administrators:** Manage users, oversee system operations
- 👥 **Clinical Assistants:** Onboard patients, manage medical histories

---

## 🚀 Key Features

### 🧠 **Advanced AI Engine**
- **Model Architecture:** `LGMaeDRNet` (Local-Global Masked Autoencoder with Dual-Branch Design)
    - **Backbone:** Swin Transformer (global context extraction)
    - **Lesion Module:** CNN-based microaneurysm & hemorrhage detector
    - **Graph Network:** Captures spatial topology between lesions
    - **Cascade Classifier:** Multi-head output (Grade, Referability, Severity)

- **Clinical Accuracy:**
    - 5-stage classification (0-4): No DR, Mild, Moderate, Severe, Proliferative
    - Confidence scores for clinical decision support
    - Designed for high sensitivity/specificity in screening contexts

### 🛡️ **Role-Based Access Control (RBAC)**
| Role | Capabilities |
|------|--------------|
| **Admin** | Manage doctor accounts, system oversight, monitor all operations |
| **Doctor** | Perform diagnosis, manage patients/assistants, generate PDF reports |
| **Assistant** | Onboard patients, review histories (no diagnosis privileges) |

### 📋 **Clinical Workflow & Audit**
- **ID Generation System:**
    - Immutable, auto-incrementing IDs for audit trails
    - Format: `DOC-YYMMDD-RRRR` (doctors), `PAT-DOC_RRRR-YYMMDD-RRRR` (patients)
    - Atomic counters prevent ID collisions

- **Clinical Documentation:**
    - Hospital-grade PDF reports (A4 size, professional layout)
    - Embedded XAI visuals with findings summary
    - Confidential watermarking and page numbering

- **Security:**
    - SHA-256 password hashing
    - Role-based access enforcement
    - ID-based login (not username)
    - Local secure storage with filesystem isolation

### 🎨 **Explainable AI (XAI) Engine**
Unlike "black box" AI, DR-Net provides **three complementary visual explanations:**

| Visual | Purpose | Clinical Use |
|--------|---------|--------------|
| **Graph Topology** | Clusters detected lesions, draws ROI contours | Localize pathology, verify model attention |
| **Thermal Heatmap** | Smooth attention map highlighting zones | Identify high-risk retinal areas |
| **Digital Angiography** | Red-free contrast enhancement | Visualize vascular damage, microaneurysms |

---

## 🛠️ System Architecture

### **1. AI Core (`models/` directory)**

#### **`architecture.py` – LGMaeDRNet Model**
- **Components:**
    - `BinaryCascade`: 3-stage binary classifiers for cascade learning
    - `LesionNodeExtractor`: Identifies top-K lesion nodes from feature maps
    - `LGMaeDRNet`: Main model orchestrating backbone + lesion extraction + graph convolution

- **Training Loss:** Cascade loss combining multiple binary classification tasks
- **Input:** 384×384 RGB fundus images (normalized ImageNet stats)
- **Output:** Logits for 5 DR grades + intermediate feature maps

#### **`predictor.py` – Inference Pipeline**
- **DRSystemPredictor class:**
    - Loads trained weights (handles DataParallel conversion)
    - Applies albumentations preprocessing (resize, normalize)
    - Runs inference with GPU/CPU fallback
    - Extracts confidence scores and XAI features

- **Method:** `predict(image_path)` → (grade, confidence, img_tensor, rgb_img)
- **Method:** `generate_visuals()` → Three XAI plots

#### **`xai_engine.py` – Explainability Suite**
- **DrNetRealWorldXAI class:**
    - Registers forward/backward hooks on backbone and lesion extractor
    - Computes Integrated Gradients for attribution
    - Generates lesion topology, heatmaps, and vascular contrast
    - Cleans up GPU memory after generation

- **Key Methods:**
    - `visualize_lesion_graph_topology()`: ROI overlay with lesion clusters
    - `visualize_attention_heatmap()`: Smooth grad-CAM style attention
    - `visualize_digital_angiography()`: Red-free vascular enhancement

### **2. Backend Logic (`src/` directory)**

#### **`auth.py` – Authentication & ID Generation**
- **ID System (Atomic Counters):**
  ```
  Doctor:      DOC-YYMMDD-RRRR
  Assistant:   ASS-DOC_RRRR-YYMMDD-RRRR
  Patient:     PAT-DOC_RRRR-YYMMDD-RRRR
  Prediction:  PRE-DOC_RRRR-PAT_RRRR-YYMMDD-RRRR
  ```

- **Functions:**
    - `generate_custom_id(role, creator_id, patient_id)`: Atomic ID generation
    - `verify_login(user_id, password)`: SHA-256 hash verification
    - `register_user_db()`: Extended user registration with metadata

#### **`database_mgr.py` – SQLite Schema & CRUD**
Tables:
| Table | Purpose |
|-------|---------|
| `Users` | Doctors, Assistants, Admins (14 columns: credentials, qualifications, profile) |
| `Patients` | Patient demographics, medical history, assigned doctor |
| `Predictions` | Prediction records with image paths, grades, confidence, report paths |
| `Counters` | Atomic ID sequence storage |

- **Functions:**
    - `init_db()`: Creates schema + default admin account
    - `run_query()`: Execute SELECT/INSERT/UPDATE (row_factory for Row-like access)
    - `update_record()`, `delete_record()`: Utility CRUD

#### **`report_gen.py` – PDF Generation**
- **MedicalPDF class (inherits from FPDF):**
    - Hospital-grade headers with professional styling
    - Page borders, confidential footers, page numbering
    - Multi-section layouts (Patient Profile, Clinical Details, XAI Visuals, Summary)
    - Embeds prediction images and explanation plots

- **Function:** `generate_pdf(meta, patient, doctor_name, xai_data, img_paths, save_path)`

#### **`ui_login.py` – Authentication UI**
- Centered login form with hospital branding
- User ID + Password fields
- Secure password masking
- Error handling for invalid credentials

#### **`ui_admin.py` – Admin Dashboard**
- (Content explored: manages doctor accounts, system oversight)

#### **`ui_clinical.py` – Doctor Dashboard**
- (Content explored: diagnosis workflow, patient management, report generation)

#### **`utils.py` – Storage & File Management**
- `init_storage_structure()`: Creates directory tree
  ```
  storage/
  ├── reports/
  ├── profiles/doctor/
  ├── profiles/assistant/
  ├── profiles/patient/
  └── fundus_images/
  ```
- `save_profile_image(file, role, user_id)`: Saves profile pictures
- `setup_prediction_assets()`: Creates prediction-specific folders

### **3. Web Interface (`app.py` – Streamlit Entry Point)**
- **Configuration:**
    - Page title: "DR-Net Clinical AI"
    - Wide layout for clinical dashboards
    - Loads custom CSS from `assets/style.css`

- **Workflow:**
    - Initializes database & storage structure
    - Routes based on user role (Admin → Admin Dashboard, Doctor/Assistant → Clinical Dashboard)
    - Renders sidebar with profile image, user info, logout button
    - Maintains session state for authenticated users

---

## 📂 Complete Project Structure

```
DR_System/
├── app.py                          # 🚀 Streamlit main entry point
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── assets/
│   └── style.css                   # Custom Streamlit styling
│
├── database/
│   └── dr_system.db                # SQLite database (auto-created)
│
├── models/                         # 🧠 AI Core
│   ├── __init__.py
│   ├── architecture.py             # LGMaeDRNet model definition
│   ├── predictor.py                # Inference pipeline
│   ├── xai_engine.py               # Explainable AI visualization
│   └── lgmae_drnet_final.pt        # ⚠️ REQUIRED: Trained model weights
│
├── src/                            # 🔧 Backend Logic
│   ├── __init__.py
│   ├── auth.py                     # User authentication & ID generation
│   ├── database_mgr.py             # Database schema & CRUD operations
│   ├── report_gen.py               # PDF report generation
│   ├── ui_login.py                 # Login page
│   ├── ui_admin.py                 # Admin dashboard
│   ├── ui_clinical.py              # Doctor/clinical workflow
│   └── utils.py                    # Storage & file management
│
└── storage/                        # 💾 Local Data Storage
    ├── fundus_images/              # Patient retinal images (organized by patient/prediction ID)
    ├── profiles/
    │   ├── doctor/                 # Doctor profile pictures
    │   ├── assistant/              # Assistant profile pictures
    │   └── patient/                # Patient profile pictures
    └── reports/                    # Generated PDF clinical reports
```

---

## 📋 Dependencies

**Python 3.8+** required. See `requirements.txt`:

### **Core Framework**
- `streamlit>=1.28.0` – Web UI framework
- `torch>=2.0.0` – Deep learning framework
- `torchvision>=0.15.0` – Vision utilities

### **Model & Image Processing**
- `timm>=0.9.2` – Swin Transformer backbone
- `albumentations>=1.3.1` – Advanced image augmentation
- `opencv-python-headless>=4.8.0` – Image processing
- `matplotlib>=3.7.1` – Visualization & XAI plots

### **Data & Analysis**
- `numpy>=1.24.3` – Numerical computing
- `pandas>=2.0.0` – Tabular data
- `scipy>=1.10.1` – Scientific computing

### **Explainability**
- `captum>=0.6.0` – Attribution methods (Integrated Gradients)

### **Reporting**
- `fpdf>=1.7.2` – PDF generation

---

## 🚀 Getting Started

### **1. Prerequisites**
- Python 3.8 or higher
- CUDA 11.8+ (optional but recommended for GPU inference)
- ~2GB disk space for model weights + data

### **2. Installation**

```bash
# Clone or navigate to project directory
cd D:\00_Projects\DR_System

# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### **3. Pre-requisites for Running**
⚠️ **Critical:** The trained model weights file (`models/lgmae_drnet_final.pt`) must be present before running the application.
- File size: ~300MB
- Ensure it's placed at: `models/lgmae_drnet_final.pt`

### **4. Launch Application**

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`

### **5. Default Credentials**
| Field | Value |
|-------|-------|
| **User ID** | `ADM-SYSTEM-001` |
| **Password** | `admin123` |

⚠️ **Security Note:** Change admin password immediately after first login in a production environment.

---

## 📖 Usage Guide

### **Admin Workflow**
1. Log in with admin credentials
2. Create new doctor accounts with specialization & qualifications
3. Monitor system health and user activity
4. Manage doctor account permissions

### **Doctor Workflow**
1. Log in with doctor ID
2. **Register Patient:** Collect demographics, medical history, contact info
3. **Upload Fundus Image:** Select patient, upload retinal image
4. **View Results:**
    - Automated DR grade (0-4)
    - Confidence score
    - 3 XAI explanatory visuals
5. **Generate Report:** Create PDF with findings + explanations for medical record
6. **Manage Assistants:** Delegate patient onboarding tasks

### **Assistant Workflow**
1. Log in with assistant ID
2. Onboard new patients (under supervising doctor)
3. Review patient medical histories
4. ⚠️ Cannot perform diagnosis (by design)

---

## 🔬 AI Model Details

### **LGMaeDRNet Architecture**
```
Input Image (384×384×3)
        ↓
[Swin Transformer Backbone] ← Global Context Extraction
        ↓
[Lesion Node Extractor] ← Topk lesion detection (K=32)
        ↓
[Graph Convolution] ← Spatial topology modeling
        ↓
[Cascade Classifiers] ← Binary multi-task learning
        ↓
Output: Grade (0-4), Referability, Severity
```

### **Training Details**
- **Dataset:** Presumed to be from standard DR datasets (e.g., EyePACS, Messidor, APTOS)
- **Output Classes:** 5 (No DR, Mild, Moderate, Severe, Proliferative)
- **Loss Function:** Cascade loss (3 binary classification heads)
- **Optimization:** Standard supervised learning with class imbalance handling

### **Inference Performance**
- **Latency:** ~2-5 seconds per image (GPU-dependent)
- **Memory:** ~2GB GPU VRAM or ~4GB CPU RAM
- **Throughput:** Ideal for real-time clinical use

---

## 🛡️ Security Considerations

### **Implemented**
✅ SHA-256 password hashing  
✅ Role-based access control (RBAC)  
✅ Immutable audit IDs with timestamps  
✅ Local data isolation (no cloud sync)  
✅ ID-based login (not username)

### **Recommendations for Production**
⚠️ Use bcrypt or Argon2 instead of SHA-256  
⚠️ Implement HTTPS/TLS encryption  
⚠️ Add database encryption at rest  
⚠️ Enable 2FA for admin accounts  
⚠️ Regular security audits and penetration testing  
⚠️ HIPAA compliance measures (for healthcare deployment)  
⚠️ Implement comprehensive logging & monitoring

---

## 📊 Database Schema

### **Users Table**
```sql
CREATE TABLE Users (
  id TEXT PRIMARY KEY,              -- Unique user ID
  username TEXT,                    -- Legacy field
  password_hash TEXT,               -- SHA-256 hash
  role TEXT,                        -- 'admin' | 'doctor' | 'assistant'
  full_name TEXT,
  email TEXT,
  phone TEXT,
  specialization TEXT,              -- E.g., "Retina Specialist"
  qualification TEXT,               -- E.g., "MD, FRCS"
  license_id TEXT,                  -- Medical license
  address TEXT,
  creator_id TEXT,                  -- Who registered this user
  profile_image TEXT,               -- File path to profile picture
  created_at TEXT                   -- ISO timestamp
)
```

### **Patients Table**
```sql
CREATE TABLE Patients (
  id TEXT PRIMARY KEY,              -- PAT-DOC_RRRR-YYMMDD-RRRR
  full_name TEXT,
  dob TEXT,                         -- Date of birth
  gender TEXT,                      -- M/F/Other
  phone TEXT,
  blood_group TEXT,
  diabetes_history TEXT,            -- Type 1/2, duration
  emergency_contact TEXT,
  address TEXT,
  assigned_doctor_id TEXT,          -- Doctor managing this patient
  creator_id TEXT,                  -- Assistant who registered
  profile_image TEXT,               -- Optional patient photo
  created_at TEXT                   -- Registration timestamp
)
```

### **Predictions Table**
```sql
CREATE TABLE Predictions (
  id TEXT PRIMARY KEY,              -- PRE-DOC_RRRR-PAT_RRRR-YYMMDD-RRRR
  patient_id TEXT,
  doctor_id TEXT,
  performed_by TEXT,               -- Username who ran diagnosis
  image_path TEXT,                 -- Path to fundus image
  grade INTEGER,                   -- 0-4 severity grade
  label TEXT,                      -- Human-readable label (e.g., "Moderate DR")
  confidence REAL,                 -- 0.0-1.0 confidence score
  report_path TEXT,               -- Path to generated PDF
  created_at TEXT                 -- Prediction timestamp
)
```

### **Counters Table**
```sql
CREATE TABLE Counters (
  key TEXT PRIMARY KEY,            -- "DOC-YYMMDD", "PAT-DOC_RRRR-YYMMDD", etc.
  last_value INTEGER               -- Last used sequence number
)
```

---

## 🐛 Troubleshooting

### **Model Loading Error**
**Error:** `Error loading model: No such file or directory`  
**Solution:** Ensure `models/lgmae_drnet_final.pt` exists and has sufficient disk space.

### **Database Lock Error**
**Error:** `database is locked`  
**Solution:** Close other Streamlit processes or restart the app.

### **CUDA Out of Memory**
**Error:** `CUDA out of memory`  
**Solution:** Use CPU mode (model will auto-fallback) or reduce batch size.

### **Image Not Found in Reports**
**Error:** XAI visuals missing in PDF  
**Solution:** Check `storage/fundus_images/` permissions and ensure plots are generated successfully.

---

## 📝 Development Notes

### **Extending the System**
- **Add New DR Grades:** Modify `architecture.py` classifier output, update `ui_clinical.py` UI
- **Integrate New XAI Methods:** Extend `xai_engine.py` with additional attribution techniques
- **Connect External Database:** Replace SQLite in `database_mgr.py` with PostgreSQL/MySQL
- **Deploy to Production:** Package as Docker container, use gunicorn + reverse proxy

### **Code Organization**
- `models/` contains pure PyTorch implementations (GPU-agnostic)
- `src/` contains business logic (independent of Streamlit)
- `app.py` is the UI orchestrator (Streamlit-only code)
- `storage/` is dynamically managed (avoid direct edits)

---

## 📄 License

[Insert appropriate license here - e.g., MIT, Apache 2.0, or proprietary]

---

## 👥 Authors & Contributors

**Project:** DR-Net Clinical CDSS  
**Status:** Active Development  
**Last Updated:** March 2026

For questions or contributions, contact the development team.

---

## 📞 Support & Contact

- **Bug Reports:** [GitHub Issues / Internal Tracker]
- **Feature Requests:** [GitHub Discussions / Internal Portal]
- **Clinical Questions:** Contact Dr. [Ophtalmology Lead]
- **Technical Support:** [Support Email / Slack Channel]

---

## ⚠️ Disclaimer

**DR-Net is a Clinical Decision Support System (CDSS).**

- **NOT a replacement** for professional medical judgment
- **Requires validation** by licensed ophthalmologists
- **Always obtain informed patient consent** before use
- **Maintain backup paper records** for regulatory compliance
- **Use only within approved clinical protocols**

---
