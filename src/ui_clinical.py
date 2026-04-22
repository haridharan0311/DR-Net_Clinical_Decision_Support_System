import streamlit as st
import os
import time
import logging
import tempfile
import pandas as pd
from PIL import Image
from datetime import datetime
from src.database_mgr import run_query, update_record, delete_record
from src.auth import generate_custom_id, register_user_db
from models.predictor import DRSystemPredictor
from src.report_gen import generate_pdf
from src.utils import save_profile_image, setup_prediction_assets
import altair as alt
from src.constants import (
    ROLE_DOCTOR, ROLE_ADMIN, BLOOD_GROUPS, GENDER_OPTIONS, DR_LABELS, DR_RISK_LEVELS,
    GRADE_COLORS, NAV_PATIENTS, NAV_ADD_PATIENT, NAV_HISTORY, NAV_AI, NAV_ASSISTANTS,
    NAV_PROGRESSION
)

log = logging.getLogger(__name__)

# ─── CACHED MODEL LOADER ─────────────────────────────────────────────────────
# The model is loaded ONCE per server session, not on every click.
@st.cache_resource(show_spinner="🧠 Loading AI Model into memory (first run only)...")
def _load_predictor():
    return DRSystemPredictor()

# ─── CONFIRMATION DIALOGS ─────────────────────────────────────────────────────
@st.dialog("⚠️ Confirm Patient Deletion")
def _delete_patient_dialog(patient_id: str, patient_name: str):
    st.warning(f"You are about to permanently delete **{patient_name}**.")
    st.error("All diagnosis history will be lost. This **cannot be undone**.")
    c1, c2 = st.columns(2)
    if c1.button("🗑 Yes, Delete", type="primary", width="stretch"):
        delete_record("Patients", patient_id)
        st.rerun()
    if c2.button("Cancel", width="stretch"):
        st.rerun()

@st.dialog("⚠️ Confirm Assistant Deletion")
def _delete_assistant_dialog(assistant_id: str, assistant_name: str):
    st.warning(f"You are about to permanently delete **{assistant_name}'s** account.")
    st.error("This action **cannot be undone**.")
    c1, c2 = st.columns(2)
    if c1.button("🗑 Yes, Delete", type="primary", width="stretch"):
        delete_record("Users", assistant_id)
        st.rerun()
    if c2.button("Cancel", width="stretch"):
        st.rerun()

# ─── HELPER ──────────────────────────────────────────────────────────────────
def _grade_color(grade: int) -> str:
    return GRADE_COLORS.get(grade, "gray")

# ─────────────────────────────────────────────────────────────────────────────
def render_clinical_dashboard(user: dict):
    role = user["role"]

    menu_opts = [NAV_PATIENTS, NAV_ADD_PATIENT, NAV_HISTORY]
    if role == ROLE_DOCTOR:
        menu_opts.extend([NAV_AI, NAV_PROGRESSION, NAV_ASSISTANTS])

    selection = st.sidebar.radio("Navigation", menu_opts)

    # =========================================================
    # 1. MANAGE PATIENTS (VIEW & EDIT)
    # =========================================================
    if selection == NAV_PATIENTS:
        st.header("📂 Patient Registry")

        did = user["id"] if role == ROLE_DOCTOR else user["creator_id"]
        pats = run_query("SELECT * FROM Patients WHERE assigned_doctor_id=?", (did,), fetch="all")

        q = st.text_input("🔍 Search Patient (Name or ID)", "")

        if not pats:
            st.info("No patients found. Use **➕ Add Patient** to register one.")
        else:
            for p_row in pats:
                p = dict(p_row)

                # Search filter
                if q.lower() not in p["full_name"].lower() and q not in str(p["id"]):
                    continue

                with st.expander(f"{p['full_name']}  -  {p['id']}", expanded=False):
                    c1, c2 = st.columns([1, 3])

                    with c1:
                        if p["profile_image"] and os.path.exists(p["profile_image"]):
                            st.image(p["profile_image"], width=120)
                        else:
                            st.image("https://cdn-icons-png.flaticon.com/512/3233/3233515.png", width=100)

                    with c2:
                        st.markdown(f"**Gender:** {p.get('gender', 'N/A')}  |  **DOB:** {p['dob']}  |  **Blood:** {p['blood_group']}")
                        st.markdown(f"**Phone:** {p['phone']}")
                        st.markdown(f"**Emergency:** {p.get('emergency_contact', 'N/A')}")
                        st.markdown(f"**Address:** {p.get('address', 'N/A')}")
                        st.info(f"**Diabetes History:** {p['diabetes_history']}")

                    # --- ACTION BUTTONS ---
                    ac1, ac2 = st.columns(2)
                    if ac1.button("✏️ Edit Details", key=f"edit_btn_{p['id']}"):
                        st.session_state[f"edit_mode_{p['id']}"] = True

                    if ac2.button("🗑 Delete", key=f"del_{p['id']}"):
                        _delete_patient_dialog(p["id"], p["full_name"])

                    # --- EDIT FORM ---
                    if st.session_state.get(f"edit_mode_{p['id']}", False):
                        st.markdown("---")
                        st.markdown("#### Update Patient Information")
                        with st.form(f"edit_pat_{p['id']}"):
                            c_e1, c_e2 = st.columns(2)
                            e_name  = c_e1.text_input("Name",  p["full_name"])
                            e_phone = c_e2.text_input("Phone", p["phone"])

                            c_e3, c_e4, c_e5 = st.columns(3)
                            e_dob = c_e3.date_input("Date of Birth", value=pd.to_datetime(p["dob"]))

                            bg_options = BLOOD_GROUPS
                            try:
                                bg_idx = bg_options.index(p["blood_group"])
                            except ValueError:
                                bg_idx = 0
                            e_bg = c_e4.selectbox("Blood Group", bg_options, index=bg_idx)

                            current_gender = p.get("gender", GENDER_OPTIONS[0])
                            try:
                                g_idx = GENDER_OPTIONS.index(current_gender)
                            except ValueError:
                                g_idx = 0
                            e_gender = c_e5.selectbox("Gender", GENDER_OPTIONS, index=g_idx)

                            e_emg  = st.text_input("Emergency Contact", p.get("emergency_contact", ""))
                            e_hist = st.text_area("Diabetes History", p["diabetes_history"])
                            e_addr = st.text_area("Address", p.get("address", ""))

                            st.markdown("**Profile Image**")
                            e_pic = st.file_uploader(
                                "Update Photo (leave empty to keep current)",
                                type=["jpg", "png"], key=f"e_pic_{p['id']}"
                            )

                            if st.form_submit_button("💾 Save Changes"):
                                updates = {
                                    "full_name":         e_name,
                                    "phone":             e_phone,
                                    "dob":               str(e_dob),
                                    "blood_group":       e_bg,
                                    "gender":            e_gender,
                                    "emergency_contact": e_emg,
                                    "diabetes_history":  e_hist,
                                    "address":           e_addr,
                                }
                                if e_pic:
                                    updates["profile_image"] = save_profile_image(e_pic, "patient", p["id"])
                                update_record("Patients", p["id"], updates)
                                st.success("Patient updated successfully!")
                                st.session_state[f"edit_mode_{p['id']}"] = False
                                st.rerun()

    # =========================================================
    # 2. ADD PATIENT
    # =========================================================
    elif selection == NAV_ADD_PATIENT:
        st.header("➕ Register New Patient")
        with st.form("new_pat_form"):
            st.subheader("Personal Information")
            c1, c2, c3 = st.columns(3)
            fn     = c1.text_input("Full Name")
            dob    = c2.date_input("Date of Birth")
            gender = c3.selectbox("Gender", GENDER_OPTIONS)

            c4, c5, c6 = st.columns(3)
            ph  = c4.text_input("Phone Number")
            bg  = c5.selectbox("Blood Group", BLOOD_GROUPS)
            emc = c6.text_input("Emergency Contact")

            addr = st.text_area("Residential Address", height=80)

            st.subheader("Medical Profile")
            diab = st.text_input("Diabetes History (type, duration, medications)")
            pic  = st.file_uploader("Patient Photo", type=["jpg", "png"])

            if st.form_submit_button("✅ Register Patient", width="stretch"):
                if fn and ph:
                    creator_id = user["id"] if role == ROLE_DOCTOR else user["creator_id"]
                    pid   = generate_custom_id("patient", creator_id=creator_id)
                    ppath = save_profile_image(pic, "patient", pid)
                    run_query(
                        """INSERT INTO Patients
                           (id, full_name, dob, gender, phone, blood_group, diabetes_history,
                            assigned_doctor_id, profile_image, address, emergency_contact, created_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (pid, fn, str(dob), gender, ph, bg, diab,
                         creator_id, ppath, addr, emc, str(datetime.now()))
                    )
                    st.success(f"✅ Patient Registered!  ID: `{pid}`")
                else:
                    st.error("Name and Phone are required.")

    # =========================================================
    # 3. HISTORY (PATIENT-FIRST WORKFLOW)
    # =========================================================
    elif selection == NAV_HISTORY:
        st.header("📜 Diagnosis History")

        did      = user["id"] if role == ROLE_DOCTOR else user["creator_id"]
        patients = run_query(
            "SELECT id, full_name FROM Patients WHERE assigned_doctor_id=?", (did,), fetch="all"
        )

        if not patients:
            st.info("No patients found. Please add a patient first.")
        else:
            patient_map = {f"{p['full_name']} ({p['id']})": p["id"] for p in patients}

            # ── Search / select row
            col_search, col_select = st.columns([1, 2])
            with col_search:
                hist_search = st.text_input("🔍 Filter patients", "", placeholder="Type name…")
            with col_select:
                filtered_keys = [k for k in patient_map if hist_search.lower() in k.lower()]
                selected_label = st.selectbox(
                    "Select Patient",
                    ["-- Select --"] + filtered_keys,
                    key="history_patient_select"
                )

            if selected_label != "-- Select --":
                selected_pid = patient_map[selected_label]

                history_data = run_query(
                    """SELECT id AS pred_id, created_at, label, confidence, report_path
                       FROM Predictions
                       WHERE patient_id = ?
                       ORDER BY created_at DESC""",
                    (selected_pid,), fetch="all"
                )

                st.markdown("---")

                if not history_data:
                    patient_display = selected_label.split("(")[0].strip()
                    st.warning(f"No diagnosis history found for **{patient_display}**.")
                else:
                    patient_display = selected_label.split("(")[0].strip()
                    st.subheader(f"History for {patient_display}")
                    st.caption(f"{len(history_data)} record(s) found")

                    # Table header
                    h1, h2, h3, h4 = st.columns([2, 2, 1, 2])
                    h1.markdown("**Date / Time**")
                    h2.markdown("**Diagnosis**")
                    h3.markdown("**Conf.**")
                    h4.markdown("**Actions**")
                    st.divider()

                    for row in history_data:
                        rec = dict(row)
                        r1, r2, r3, r4 = st.columns([2, 2, 1, 2])

                        # Date formatting
                        try:
                            dt = pd.to_datetime(rec["created_at"])
                            date_str = dt.strftime("%Y-%m-%d | %H:%M")
                        except Exception:
                            date_str = rec["created_at"]
                        r1.write(date_str)

                        # Diagnosis colouring
                        lbl = rec["label"]
                        if "No DR" in lbl:
                            color = "green"
                        elif "Mild" in lbl or "Moderate" in lbl:
                            color = "orange"
                        else:
                            color = "red"
                        r2.markdown(f":{color}[**{lbl}**]")

                        # Confidence — stored as 0-1 float
                        conf_val = rec["confidence"]
                        r3.write(f"{conf_val * 100:.1f}%")

                        # Download button
                        r_path = rec["report_path"]
                        if r_path and os.path.exists(r_path):
                            with open(r_path, "rb") as f:
                                r4.download_button(
                                    label="📄 Download PDF",
                                    data=f,
                                    file_name=f"Report_{rec['pred_id']}.pdf",
                                    mime="application/pdf",
                                    key=f"dl_{rec['pred_id']}",
                                    width="stretch",
                                )
                        else:
                            r4.error("File missing")

                        st.divider()

    # =========================================================
    # 4. AI DIAGNOSIS (Doctors only)
    # =========================================================
    elif selection == NAV_AI:
        st.header("🩺 AI Diagnostics")

        pats = run_query(
            "SELECT id, full_name FROM Patients WHERE assigned_doctor_id=?",
            (user["id"],), fetch="all"
        )
        if not pats:
            st.warning("No patients found. Please register a patient first.")
            st.stop()

        pmap           = {f"{p['full_name']} ({p['id']})": p["id"] for p in pats}
        selected_label = st.selectbox("Select Patient", list(pmap.keys()))
        pid            = pmap[selected_label]

        uploaded_file = st.file_uploader(
            "Upload Retinal Fundus Image", type=["jpg", "png", "jpeg"]
        )

        doc_notes = st.text_area("🗒️ Clinical Observations / Notes", placeholder="Enter any visible pathology or patient complaints...", height=100)

        if uploaded_file and st.button("⚡ Run AI Analysis", type="primary"):
            status = st.status("🚀 Initializing AI Engine...", expanded=True)
            try:
                # 1. SETUP TRANSIENT WORKSPACE
                pred_id = generate_custom_id("prediction", user["id"], pid)
                report_path = setup_prediction_assets(pid, pred_id)

                with tempfile.TemporaryDirectory() as fundus_dir:
                    status.write("🔍 Resizing & Preprocessing Image...")
                    org_path = os.path.join(fundus_dir, "original.png")

                    image = Image.open(uploaded_file).convert("RGB")
                    image = image.resize((384, 384))
                    image.save(org_path)
                    time.sleep(0.3)

                    # 2. INFERENCE
                    status.write("🧠 Running Deep Learning Model...")
                    predictor = _load_predictor()
                    grade, conf, img_t, img_rgb, probs = predictor.predict(org_path)
                    lbl      = DR_LABELS[grade]
                    conf_pct = conf * 100
                    time.sleep(0.3)

                    # 3. XAI GENERATION
                    status.write("✨ Generating Explainability Maps...")
                    visuals, report_txt = predictor.generate_visuals(img_t, grade, img_rgb)

                    img_assets = {"Original Fundus": org_path}
                    for k, fig in visuals.items():
                        clean_k = k.replace(" ", "_").replace(":", "")
                        p_path  = os.path.join(fundus_dir, f"{clean_k}.png")
                        fig.savefig(p_path, bbox_inches="tight", dpi=120)
                        img_assets[k] = p_path

                    # 5. GENERATE PDF REPORT
                    status.write("📄 Binding Final Medical Report...")
                    pat_data = run_query("SELECT * FROM Patients WHERE id=?", (pid,), fetch="one")
                    if pat_data: pat_data = dict(pat_data)

                    # Build logic trace and risk for the report
                    logic_rows = []
                    for i, stage_name in enumerate(DR_LABELS):
                        if i < grade:
                            logic_rows.append({"Decision": "RULE OUT", "Stage": stage_name, "Clinical Logic": "Evidence exceeds stage"})
                        elif i == grade:
                            logic_rows.append({"Decision": "MATCH", "Stage": stage_name, "Clinical Logic": "All criteria met"})
                        else:
                            logic_rows.append({"Decision": "RULE OUT", "Stage": stage_name, "Clinical Logic": "Evidence insufficient"})
                    
                    risk_label = DR_RISK_LEVELS[grade]

                    xai_full_data = {
                        "assessment":  {"grade": lbl, "conf": conf_pct, "risk": risk_label},
                        "biomarkers":  [
                            {"Biomarker": "Referable Signs (S1)", "Result": "POSITIVE" if grade >= 1 else "NEGATIVE", "Interpretation": "Vascular lesions" if grade >= 1 else "None"},
                            {"Biomarker": "Severity Index (S2)",  "Result": "POSITIVE" if grade >= 2 else "NEGATIVE", "Interpretation": "Exudates/Hemorrhages" if grade >= 2 else "None"},
                            {"Biomarker": "Proliferation (S3)",   "Result": "POSITIVE" if grade == 4 else "NEGATIVE", "Interpretation": "Neovascularisation" if grade == 4 else "None"},
                        ],
                        "logic": logic_rows
                    }
                    meta = {
                        "id": pred_id, "date": datetime.now().strftime("%Y-%m-%d"), 
                        "grade": grade, "label": lbl, "conf": conf_pct, "probs": [float(p) for p in probs],
                        "doctor_notes": doc_notes
                    }

                    generate_pdf(meta, pat_data, user["full_name"], xai_full_data, img_assets, report_path)
                    status.update(label="✅ Analysis Complete!", state="complete", expanded=False)

                    # ─── RESULTS ──────────────────────────────────────────────────
                    st.divider()
                    
                    # Store Results (image_path = None to save space)
                    run_query(
                        "INSERT INTO Predictions (id, patient_id, doctor_id, performed_by, image_path, grade, label, confidence, report_path, created_at, doctor_notes) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (pred_id, pid, user["id"], user["full_name"], None, grade, lbl, conf, report_path, str(datetime.now()), doc_notes)
                    )

                    # Colour-coded diagnosis banner
                    color     = _grade_color(grade)
                    risk      = DR_RISK_LEVELS[grade]

                    # 4A. TOP SUMMARY CARD
                    st.markdown(f'<div class="grade-pulse-{grade}">', unsafe_allow_html=True)
                    with st.container(border=True):
                        b1, b2, b3 = st.columns([1, 1, 1])
                        with b1:
                            st.markdown("<p style='margin:0; color:#8b949e; font-size:0.9rem;'>AI DIAGNOSIS</p>", unsafe_allow_html=True)
                            st.markdown(f"<h2 style='margin:0; color:{color};'>{lbl}</h2>", unsafe_allow_html=True)
                            st.caption(f"Classification: Grade {grade}")
                        with b2:
                            st.markdown("<p style='margin:0; color:#8b949e; font-size:0.9rem;'>CONFIDENCE</p>", unsafe_allow_html=True)
                            st.markdown(f"<h2 style='margin:0; color:#00f5ff;'>{conf_pct:.1f}%</h2>", unsafe_allow_html=True)
                            st.progress(float(conf))
                        with b3:
                            st.markdown("<p style='margin:0; color:#8b949e; font-size:0.9rem;'>RISK PROFILE</p>", unsafe_allow_html=True)
                            risk_emoji = ["✅", "🟡", "🟠", "🔴", "🚨"][grade]
                            st.markdown(f"<h2 style='margin:0;'>{risk_emoji} {risk}</h2>", unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)

                    # 4B. GRADE PROBABILITY BREAKDOWN
                    st.markdown("#### 📊 Grade Probability Breakdown")
                    prob_df = pd.DataFrame({
                        "Grade": [f"Grade {i} - {DR_LABELS[i]}" for i in range(5)],
                        "Probability (%)": [round(float(p) * 100, 2) for p in probs],
                    })
                    st.dataframe(
                        prob_df.style.highlight_max(subset=["Probability (%)"], color="#1a4a1a"),
                        width="stretch", hide_index=True
                    )

                    # 4C. VISUAL EVIDENCE (Transiently displayed)
                    st.markdown("#### 👁️ Visual Evidence")
                    vis_values = list(img_assets.values())
                    vis_keys   = list(img_assets.keys())

                    # -- Image Evidence Grid --------------------------------------
                    for i in range(0, len(vis_values), 2):
                        cols = st.columns(2)
                        for idx, col in enumerate(cols):
                            img_idx = i + idx
                            if img_idx < len(vis_values):
                                with col:
                                    st.markdown(f"""
                                        <div style='background: rgba(255,255,255,0.03); padding: 8px; border-radius: 12px; border: 1px solid #30363d; margin-bottom: 15px;'>
                                            <p style='margin: 0 0 5px 0; font-size: 0.8rem; color: #8b949e; text-align: center;'>{vis_keys[img_idx]}</p>
                                        </div>
                                    """, unsafe_allow_html=True)
                                    st.image(vis_values[img_idx], width="stretch")

                    st.markdown("---")
                    st.subheader("📝 Explainable AI (XAI) Findings")

                    # 4D. PATIENT ASSESSMENT
                    st.markdown("##### 1️⃣ Patient Assessment")
                    with st.container(border=True):
                        k1, k2, k3 = st.columns(3)
                        k1.markdown("**Diagnosis**")
                        k1.markdown(f":{color}[**{lbl}**]")
                        k2.markdown("**Model Confidence**")
                        k2.markdown(f"**{conf_pct:.1f}%**")
                        k3.markdown("**Clinical Risk**")
                        k3.markdown(f":{color}[**{risk}**]")

                    # 4E. BIOMARKERS
                    st.markdown("##### 2️⃣ Clinical Biomarkers (GNN Detection)")
                    bm_df = pd.DataFrame(xai_full_data["biomarkers"])
                    st.dataframe(bm_df, width="stretch", hide_index=True)

                    # 4F. DIFFERENTIAL DIAGNOSIS
                    st.markdown("##### 3️⃣ Differential Diagnosis (Logic Trace)")
                    # Build logic trace as before
                    logic_rows = []
                    for i, stage_name in enumerate(DR_LABELS):
                        if i < grade:
                            logic_rows.append({"Decision": "RULE OUT", "Stage": stage_name, "Clinical Logic": "Evidence exceeds stage"})
                        elif i == grade:
                            logic_rows.append({"Decision": "MATCH", "Stage": stage_name, "Clinical Logic": "All criteria met"})
                        else:
                            logic_rows.append({"Decision": "RULE OUT", "Stage": stage_name, "Clinical Logic": "Evidence insufficient"})
                    st.dataframe(pd.DataFrame(logic_rows), width="stretch", hide_index=True)

                    st.divider()
                    with open(report_path, "rb") as f:
                        st.download_button(
                            "📥 Download Full Medical Report (PDF)",
                            f,
                            file_name=f"{pred_id}.pdf",
                            mime="application/pdf",
                            type="primary",
                            width="stretch",
                        )
            except Exception as exc:
                log.exception("AI Diagnosis failed")
                st.error(f"❌ Error during analysis: {exc}")

    # =========================================================
    # 5. ASSISTANTS (Doctors only)
    # =========================================================
    elif selection == NAV_ASSISTANTS:
        st.header("👥 Manage Assistants")

        tab_list, tab_create = st.tabs(["View & Manage", "➕ Create New Assistant"])

        with tab_list:
            assts = run_query(
                "SELECT * FROM Users WHERE creator_id=? AND role='assistant'",
                (user["id"],), fetch="all"
            )
            if not assts:
                st.info("No assistants found. Use **➕ Create New Assistant** to add one.")
            else:
                for a_row in assts:
                    a = dict(a_row)
                    with st.expander(f"Assistant: {a['full_name']} (ID: {a['id']})"):
                        c1, c2 = st.columns([1, 4])
                        with c1:
                            if a.get("profile_image") and os.path.exists(a["profile_image"]):
                                st.image(a["profile_image"], width=100)
                            else:
                                st.image("https://cdn-icons-png.flaticon.com/512/3233/3233515.png", width=100)
                        with c2:
                            st.write(f"**Email:** {a.get('email', 'N/A')}")
                            st.write(f"**Phone:** {a.get('phone', 'N/A')}")
                            st.write(f"**Joined:** {a['created_at']}")

                        btn_c1, btn_c2 = st.columns(2)
                        if btn_c1.button("✏️ Edit Details", key=f"edit_btn_{a['id']}"):
                            st.session_state[f"edit_ast_{a['id']}"] = True
                        if btn_c2.button("🗑 Delete Account", key=f"del_btn_{a['id']}"):
                            _delete_assistant_dialog(a["id"], a["full_name"])

                        if st.session_state.get(f"edit_ast_{a['id']}", False):
                            st.markdown("---")
                            st.markdown("#### Update Assistant Details")
                            with st.form(f"form_edit_ast_{a['id']}"):
                                new_name  = st.text_input("Full Name", a["full_name"])
                                new_email = st.text_input("Email",     a.get("email", ""))
                                new_phone = st.text_input("Phone",     a.get("phone", ""))
                                new_pwd   = st.text_input("Reset Password", type="password", placeholder="Leave blank to keep current")
                                new_pic   = st.file_uploader("Update Profile Photo", type=["jpg", "png"])

                                if st.form_submit_button("💾 Save Changes", width="stretch"):
                                    updates = {
                                        "full_name": new_name,
                                        "email":     new_email,
                                        "phone":     new_phone,
                                    }
                                    if new_pwd:
                                        updates["password"] = new_pwd   # auto-hashed in update_record
                                    if new_pic:
                                        updates["profile_image"] = save_profile_image(new_pic, "assistant", a["id"])
                                    update_record("Users", a["id"], updates)
                                    st.success("Assistant details updated!")
                                    st.session_state[f"edit_ast_{a['id']}"] = False
                                    st.rerun()

        with tab_create:
            st.subheader("Register New Assistant")
            with st.form("add_assistant_form"):
                c1, c2 = st.columns(2)
                a_name  = c1.text_input("Full Name")
                a_phone = c2.text_input("Phone Number")

                c3, c4 = st.columns(2)
                a_email = c3.text_input("Email Address")
                a_pwd   = c4.text_input("Set Password", type="password")

                a_pic = st.file_uploader("Profile Photo", type=["jpg", "png"])

                if st.form_submit_button("Create Account", width="stretch"):
                    if a_name and a_email and a_pwd:
                        aid   = generate_custom_id("assistant", creator_id=user["id"])
                        ppath = save_profile_image(a_pic, "assistant", aid)
                        register_user_db(
                            aid, a_pwd, "assistant", a_name, a_email, a_phone,
                            "Assistant", "N/A", "N/A", "N/A", user["id"], ppath
                        )
                        st.success(f"✅ Assistant Created!  ID: `{aid}`")
                    else:
                        st.error("Name, Email, and Password are required.")

    # =========================================================
    # 7. PROGRESSION (Doctors only)
    # =========================================================
    elif selection == NAV_PROGRESSION:
        _render_progression(user)


# ─── PROGRESSION RENDERER ────────────────────────────────────────────────────
def _render_progression(user: dict):
    st.header("📈 Patient Progression Tracking")
    did = user["id"] if user["role"] == ROLE_DOCTOR else user["creator_id"]
    
    patients = run_query(
        "SELECT id, full_name FROM Patients WHERE assigned_doctor_id=?", 
        (did,), fetch="all"
    )
    
    if not patients:
        st.info("No patients registered.")
        return

    pmap = {f"{p['full_name']} ({p['id']})": p["id"] for p in patients}
    selected_pat = st.selectbox("Select Patient to Track", list(pmap.keys()))
    pid = pmap[selected_pat]
    
    history = run_query(
        "SELECT created_at, grade, label, confidence, doctor_notes FROM Predictions WHERE patient_id=? ORDER BY created_at ASC",
        (pid,), fetch="all"
    )
    
    if not history:
        st.warning("No diagnosis history found for this patient.")
        return

    h_df = pd.DataFrame([dict(r) for r in history])
    h_df['created_at'] = pd.to_datetime(h_df['created_at'])
    
    # Line Chart of Grade
    st.subheader("Severity Trend over Time")
    trend_chart = alt.Chart(h_df).mark_line(point=True, color='#ff4b4b').encode(
        x=alt.X('created_at:T', title='Date of Visit'),
        y=alt.Y('grade:Q', title='DR Grade (0-4)', scale=alt.Scale(domain=[-0.5, 4.5])),
        tooltip=['created_at', 'label', 'confidence']
    ).properties(height=300)
    st.altair_chart(trend_chart, width='stretch')
    
    # Comparison View
    if len(history) >= 2:
        st.divider()
        st.subheader("🔍 Comparative Analysis")
        dates = h_df['created_at'].dt.strftime('%Y-%m-%d %H:%M').tolist()
        
        col1, col2 = st.columns(2)
        with col1:
            d1_str = st.selectbox("Baseline Visit", dates, index=0)
        with col2:
            d2_str = st.selectbox("Follow-up Visit", dates, index=len(dates)-1)
        
        r1 = h_df[h_df['created_at'].dt.strftime('%Y-%m-%d %H:%M') == d1_str].iloc[0]
        r2 = h_df[h_df['created_at'].dt.strftime('%Y-%m-%d %H:%M') == d2_str].iloc[0]
        
        st.markdown("---")
        m1, m2 = st.columns(2)
        with m1:
            st.metric(label=f"Baseline Grade", value=r1['label'])
            st.caption(f"Visit Date: {d1_str}")
            if r1['doctor_notes']:
                st.info(f"**Notes:** {r1['doctor_notes']}")
        with m2:
            diff = int(r2['grade']) - int(r1['grade'])
            delta_str = f"+{diff} levels (Worsening)" if diff > 0 else f"{diff} levels (Improving)" if diff < 0 else "Stable"
            st.metric(label=f"Follow-up Grade", value=r2['label'], delta=delta_str, delta_color="inverse")
            st.caption(f"Visit Date: {d2_str}")
            if r2['doctor_notes']:
                st.info(f"**Notes:** {r2['doctor_notes']}")
    else:
        st.info("Follow-up comparisons will appear once the patient has 2 or more scans.")
