# 🏥 DR-Net: Clinical Decision Support System (CDSS)
### Diabetic Retinopathy Detection using Hybrid Deep Learning & Explainable AI (XAI)

**DR-Net** is a state-of-the-art, full-stack medical application designed to assist ophthalmologists in diagnosing Diabetic Retinopathy (DR) with clinical-grade transparency. By bridging the gap between high-performance Deep Learning and human-readable medical evidence, DR-Net provides a robust platform for screening, diagnosis, and longitudinal patient monitoring.

The system utilizes a novel **LGMaeDRNet** architecture, which leverages a **Swin Transformer** for global feature extraction and a **Graph Neural Network (GNN)** to model the spatial relationships between retinal lesions. This dual-branch approach ensures that both subtle early-stage signs and widespread vascular damage are accurately captured and explained.

---

## 🎯 Project Vision & Purpose

### **The Problem**
Diabetic Retinopathy is a leading cause of blindness globally. Early detection is critical, but screening large populations requires significant specialist time. Most AI solutions act as "black boxes," providing a diagnosis without explaining *why*, which limits clinical adoption and patient trust.

### **The Solution: DR-Net**
DR-Net addresses these challenges by:
1.  **Automated Screening:** Rapidly classifying retinal fundus images into the 5 standard DR severity grades.
2.  **Explainability First:** Generating visual and logical evidence (XAI) for every prediction to assist clinical decision-making.
3.  **End-to-End Workflow:** Providing a complete clinical environment—from patient onboarding and history tracking to medical report generation.
4.  **Longitudinal Monitoring:** Tracking disease progression over months or years using interactive analytics.

---

## 🚀 Key Features & Capabilities

### 🧠 **Advanced AI Diagnostics Engine**
*   **State-of-the-Art Architecture:** Uses the `LGMaeDRNet` (Local-Global Masked Autoencoder) model.
*   **Multi-Stage Grading:** Classifies images according to the International Clinical Diabetic Retinopathy (ICDR) scale:
    *   **Grade 0:** No DR (Healthy)
    *   **Grade 1:** Mild Non-proliferative DR
    *   **Grade 2:** Moderate Non-proliferative DR
    *   **Grade 3:** Severe Non-proliferative DR
    *   **Grade 4:** Proliferative DR
*   **Confidence Analytics:** Provides a probability distribution across all grades, allowing doctors to gauge model certainty.
*   **Lesion Detection:** Automatically identifies microaneurysms, hemorrhages, and exudates via the GNN branch.

### 📈 **Patient Progression & Longitudinal Tracking**
*   **Visit History:** Maintains a complete chronological record of every scan performed for a patient.
*   **Trend Visualization:** Interactive Altair-based line charts showing the "Severity Curve" over time.
*   **Comparative Visit Analysis:** A dedicated "Progression View" that allows doctors to compare a Baseline scan with a Follow-up scan, calculating the "Delta" (improvement or worsening).
*   **Notes Integration:** Clinical observations are tied to specific visits, allowing for context-rich history review.

### 📊 **Admin Analytics & Hospital Oversight**
*   **Command Center Dashboard:** Real-time metrics for system-wide performance.
*   **Global Distribution:** Visualizes the prevalence of DR stages across the hospital's entire patient population.
*   **Staff Governance:** Admins can manage the medical staff directory, reset passwords, and audit account creation.
*   **Live Metrics:** Tracks Active Doctors, Total Patients, and Total AI Scans in real-time.

### 🛡️ **Advanced Security & RBAC**
*   **Role-Based Access Control:** Strict separation of duties between Admins, Doctors, and Assistants.
*   **Atomic Audit IDs:** A unique ID system that prevents collisions and ensures every record is traceable.
*   **Secure Storage:** Local filesystem isolation for patient data and reports, ensuring data privacy.
*   **Encryption:** SHA-256 hashing for all user credentials.

---

## 🎨 Explainable AI (XAI) Suite

The core of DR-Net's clinical value is its **Triple-Evidence Explanation** system, which generates three distinct visual maps for every diagnosis:

### **1. Graph Lesion Topology**
*   **Mechanism:** Uses Graph Neural Networks to detect and cluster pathological "nodes."
*   **Clinical Value:** Highlights specific regions of interest (ROI) with bounding contours, showing exactly where the model "sees" lesions like microaneurysms.

### **2. Integrated Gradients Heatmap**
*   **Mechanism:** Computes the attribution of each pixel to the final classification.
*   **Clinical Value:** Provides a smooth "thermal" map showing the areas of the retina that most influenced the AI's decision (e.g., focusing on the macula or peripheral hemorrhages).

### **3. Digital Red-Free Angiography**
*   **Mechanism:** AI-enhanced contrast filtering that mimics clinical red-free photography.
*   **Clinical Value:** Enhances vascular structures, making subtle microvascular abnormalities more visible to the human eye.

---

## 🛠️ Technical Architecture

### **Core Stack**
*   **Backend & Frontend:** [Streamlit](https://streamlit.io/) (Python-based interactive framework)
*   **Deep Learning:** [PyTorch](https://pytorch.org/) & [Torchvision](https://pytorch.org/vision/stable/index.html)
*   **Feature Extraction:** Swin Transformer (via `timm` library)
*   **Explainability:** [Captum](https://captum.ai/) (Model interpretability library)
*   **Database:** [SQLite](https://www.sqlite.org/index.html) with WAL (Write-Ahead Logging) mode
*   **Data Visualization:** [Altair](https://altair-viz.github.io/) & [Matplotlib](https://matplotlib.org/)
*   **PDF Generation:** [FPDF2](https://github.com/fpdf2/fpdf2)

### **AI Model Components (`models/`)**
*   **`architecture.py`**: The blueprint for `LGMaeDRNet`. It includes:
    *   **Global Branch:** Swin-T backbone for context.
    *   **Local Branch:** CNN for feature map extraction.
    *   **GNN Module:** Lesion-to-lesion spatial topology modeling.
*   **`predictor.py`**: The inference engine that handles image normalization, GPU/CPU management, and probability calculation.
*   **`xai_engine.py`**: A specialized engine that hooks into the model's layers to extract gradients and attention maps for visualization.

### **Business Logic (`src/`)**
*   **`auth.py`**: Manages the ID generation system (`DOC-...`, `PAT-...`, `PRE-...`) and password security.
*   **`database_mgr.py`**: Handles the relational database, table migrations, and SQL query execution.
*   **`report_gen.py`**: A complex PDF engine that formats patient data, XAI visuals, and clinical disclaimers into a 3-page A4 document.
*   **`ui_clinical.py` & `ui_admin.py`**: Modular UI components for the respective dashboard roles.

---

## 📂 Detailed Project Structure

```
DR-Net_Clinical_CDSS/
├── app.py                          # Main entry point & routing logic
├── requirements.txt                # Python package dependencies
├── README.md                       # Comprehensive documentation
│
├── assets/                         # UI & Branding
│   └── style.css                   # Custom Hospital-grade CSS styling
│
├── database/                       # Relational Data
│   └── dr_system.db                # SQLite database file (auto-initialized)
│
├── models/                         # 🧠 AI Core
│   ├── architecture.py             # LGMaeDRNet model implementation
│   ├── predictor.py                # Prediction & Inference wrapper
│   ├── xai_engine.py               # Explainability visualization logic
│   └── lgmae_drnet_final.pt        # ⚠️ REQUIRED: Trained model weights
│
├── src/                            # 🔧 Backend Business Logic
│   ├── auth.py                     # Security, Hashing & ID Generation
│   ├── database_mgr.py             # SQLite CRUD & Schema Management
│   ├── report_gen.py               # PDF Report Generation Logic
│   ├── ui_admin.py                 # Administrator Dashboard UI
│   ├── ui_clinical.py              # Specialist & Assistant Dashboard UI
│   ├── constants.py                # Global labels, colors, and paths
│   └── utils.py                    # Storage & Image processing utilities
│
└── storage/                        # 💾 Persistent File Storage
    ├── fundus_images/              # Original retinal scans (sorted by ID)
    ├── profiles/                   # User & Patient profile pictures
    │   ├── doctor/
    │   ├── assistant/
    │   └── patient/
    └── reports/                    # Generated PDF Clinical Reports
```

---

## 📋 Database Schema (SQL Definition)

### **1. Users Table**
Stores credentials and professional profiles for all hospital staff.
```sql
CREATE TABLE Users (
    id TEXT PRIMARY KEY,             -- Unique ID (e.g., DOC-240502-0001)
    username TEXT,                   -- Login identifier
    password_hash TEXT,              -- SHA-256 hashed password
    role TEXT,                       -- 'admin', 'doctor', 'assistant'
    full_name TEXT,
    email TEXT,
    phone TEXT,
    specialization TEXT,             -- e.g., 'Retina Specialist'
    qualification TEXT,              -- e.g., 'MD, PhD'
    license_id TEXT,                 -- Medical License Number
    address TEXT,
    creator_id TEXT,                 -- ID of the admin who created this account
    profile_image TEXT,              -- Path to profile photo
    created_at TEXT                  -- ISO Timestamp
);
```

### **2. Patients Table**
Stores clinical demographics and assignment data.
```sql
CREATE TABLE Patients (
    id TEXT PRIMARY KEY,             -- Unique Patient ID
    full_name TEXT,
    dob TEXT,                        -- Date of Birth
    gender TEXT,                     -- Gender selection
    phone TEXT,
    blood_group TEXT,                -- A+, B-, etc.
    diabetes_history TEXT,           -- Textual medical history
    emergency_contact TEXT,
    address TEXT,
    assigned_doctor_id TEXT,         -- Foreign Key to Users table
    creator_id TEXT,                 -- Staff member who registered the patient
    profile_image TEXT,              -- Path to patient photo
    created_at TEXT
);
```

### **3. Predictions Table**
The central audit log for all AI diagnoses.
```sql
CREATE TABLE Predictions (
    id TEXT PRIMARY KEY,             -- PRE-XXXX-YYYY-ZZZZ
    patient_id TEXT,                 -- Foreign Key to Patients
    doctor_id TEXT,                  -- Foreign Key to Users
    performed_by TEXT,               -- Name of the staff who ran the AI
    image_path TEXT,                 -- Path to the fundus image
    grade INTEGER,                   -- AI Result (0-4)
    label TEXT,                      -- Human-readable label
    confidence REAL,                 -- Confidence score (0.0 to 1.0)
    report_path TEXT,                -- Path to the generated PDF report
    doctor_notes TEXT,               -- Clinical observations for this visit
    created_at TEXT                  -- Timestamp
);
```

---

## 🚀 Getting Started

### **1. System Requirements**
*   **Operating System:** Windows 10/11, Ubuntu 20.04+, or macOS.
*   **Python Version:** Python 3.9 or 3.10 is recommended.
*   **Hardware:**
    *   *Minimum:* 8GB RAM, 4-core CPU.
    *   *Recommended:* 16GB RAM, NVIDIA GPU (8GB+ VRAM) for faster XAI generation.

### **2. Installation Steps**
```bash
# 1. Clone the repository
git clone https://github.com/your-org/dr-net-cdss.git
cd dr-net-cdss

# 2. Create a virtual environment
python -m venv venv

# 3. Activate the environment
# On Windows:
.\venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

### **3. Model Weights Setup**
Ensure the file `lgmae_drnet_final.pt` is placed in the `models/` directory. If you do not have the weights, contact the research team for access.

### **4. Launching the App**
```bash
streamlit run app.py
```

---

## 📖 Usage & Workflow Guide

### **A. Administrator Workflow**
1.  **Initial Setup:** Log in with `ADM-SYSTEM-001` / `admin123`.
2.  **Staff Registration:** Use the "Manage Doctors" tab to register specialists.
3.  **Hospital Monitoring:** Check the "System Overview" for live statistics and diagnosis distributions across the clinic.
4.  **Profile Management:** Update doctor qualifications or reset passwords as needed.

### **B. Specialist (Doctor) Workflow**
1.  **Patient Registry:** Navigate to "📂 Patients" to view your assigned cases.
2.  **AI Diagnosis:** Select a patient, upload a fundus image, and run "⚡ Run AI Analysis".
3.  **Review Evidence:** Examine the 3 XAI visual maps and the probability breakdown.
4.  **Clinical Notes:** Add specific observations in the text field.
5.  **Reporting:** Download the A4 PDF report to include in the patient's physical file.
6.  **Progression Tracking:** Use the "📈 Progression" tab to see if a patient's condition is improving after treatment.

### **C. Clinical Assistant Workflow**
1.  **Onboarding:** Register new patients using the "➕ Add Patient" form.
2.  **Data Management:** Update patient contact info or medical history.
3.  **History Review:** Access "📜 History" to prepare reports for the specialist.

---

## 🛡️ Security & Compliance
*   **Data Sovereignty:** DR-Net is designed for on-premise deployment. No patient data is sent to the cloud.
*   **Auditability:** Every diagnosis is signed by the staff member who performed it and timestamped.
*   **Immutable Records:** Prediction results and reports cannot be edited once generated, ensuring an accurate medical audit trail.
*   **Password Protection:** All user passwords are salted and hashed using SHA-256 before database storage.

---

## ⚠️ Medical & Legal Disclaimer

**DR-Net is a Clinical Decision Support System (CDSS) and is NOT a diagnostic device.**

1.  **Professional Oversight:** All AI-generated findings must be reviewed and validated by a licensed medical professional (Ophthalmologist).
2.  **No Automated Action:** Treatment decisions should never be based solely on DR-Net's output.
3.  **Patient Consent:** Ensure all images are captured and analyzed in accordance with local healthcare privacy laws (e.g., GDPR, HIPAA).
4.  **Software Status:** This version is for clinical research and decision support; it is not a replacement for standard clinical practice.

---

## 📝 Development & Contribution

### **Extending the System**
*   **Adding New Models:** Modify `models/architecture.py` and update the weights loader in `predictor.py`.
*   **Customizing the Report:** Edit the `MedicalPDF` class in `src/report_gen.py` to change branding or layout.
*   **New XAI Methods:** Add attribution algorithms to `models/xai_engine.py` using the `Captum` library.

### **Version History**
*   **v1.0.0:** Initial Release (Swin-T backbone).
*   **v1.0.1:** Added GNN Lesion branch & Atomic ID system.
*   **v1.0.2:** Integrated Longitudinal Progression Tracking & Altair Analytics.

---

## 👥 Support & Contact
*   **Technical Support:** [tech-support@dr-net.ai](mailto:tech-support@dr-net.ai)
*   **Clinical Research:** [research@dr-net.ai](mailto:research@dr-net.ai)
*   **Project Lead:** Dr. [Ophthalmology Lead Name]

---
**DR-Net Clinical CDSS** | *Advancing Retina Care through Explainable Intelligence* | © 2026
