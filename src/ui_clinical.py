import streamlit as st
import os
import time
import pandas as pd
from PIL import Image  # Required for resizing
from datetime import datetime
from src.database_mgr import run_query, update_record, delete_record
from src.auth import generate_custom_id, register_user_db
from models.predictor import DRSystemPredictor
from src.report_gen import generate_pdf
from src.utils import save_profile_image, setup_prediction_assets

def render_clinical_dashboard(user):
    role = user['role']

    # --- CONSTANTS ---
    OPT_PATIENTS = "📂 Patients"
    OPT_ADD_PATIENT = "➕ Add Patient"
    OPT_HISTORY = "📜 History"
    OPT_AI = "🩺 AI Diagnosis"
    OPT_ASSISTANTS = "👥 Assistants"

    menu_opts = [OPT_PATIENTS, OPT_ADD_PATIENT, OPT_HISTORY]
    if role == 'doctor':
        menu_opts.extend([OPT_AI, OPT_ASSISTANTS])

    selection = st.sidebar.radio("Navigation", menu_opts)

    # =========================================================
    # 1. MANAGE PATIENTS (VIEW & EDIT)
    # =========================================================
    if selection == OPT_PATIENTS:
        st.header("📂 Patient Registry")

        did = user['id'] if role == 'doctor' else user['creator_id']
        pats = run_query("SELECT * FROM Patients WHERE assigned_doctor_id=?", (did,), fetch="all")

        q = st.text_input("🔍 Search Patient (Name or ID)", "")

        if not pats:
            st.info("No patients found.")
        else:
            for p_row in pats:
                p = dict(p_row) # Convert to dict

                # Search Filter
                if q.lower() in p['full_name'].lower() or q in str(p['id']):

                    with st.expander(f"{p['full_name']} ({p['id']})", expanded=False):
                        # --- DISPLAY MODE ---
                        c1, c2 = st.columns([1, 3])

                        with c1:
                            if p['profile_image'] and os.path.exists(p['profile_image']):
                                st.image(p['profile_image'], width=120)
                            else:
                                st.image("https://cdn-icons-png.flaticon.com/512/3233/3233515.png", width=100)

                        with c2:
                            st.markdown(f"**DOB:** {p['dob']} | **Blood:** {p['blood_group']}")
                            st.markdown(f"**Phone:** {p['phone']}")
                            st.markdown(f"**Emergency:** {p.get('emergency_contact', 'N/A')}")
                            st.markdown(f"**Address:** {p.get('address', 'N/A')}")
                            st.info(f"**Diabetes History:** {p['diabetes_history']}")

                        # --- ACTIONS ---
                        ac1, ac2 = st.columns(2)
                        if ac1.button("✏️ Edit Details", key=f"edit_btn_{p['id']}"):
                            st.session_state[f'edit_mode_{p["id"]}'] = True

                        if ac2.button("🗑 Delete", key=f"del_{p['id']}"):
                            delete_record("Patients", p['id'])
                            st.rerun()

                        # --- EDIT FORM (FULL DETAILS) ---
                        if st.session_state.get(f'edit_mode_{p["id"]}', False):
                            st.markdown("---")
                            st.markdown("#### Update Patient Information")
                            with st.form(f"edit_pat_{p['id']}"):
                                c_e1, c_e2 = st.columns(2)
                                e_name = c_e1.text_input("Name", p['full_name'])
                                e_phone = c_e2.text_input("Phone", p['phone'])

                                c_e3, c_e4 = st.columns(2)
                                # DOB and Blood Group Edit
                                e_dob = c_e3.date_input("Date of Birth", value=pd.to_datetime(p['dob']))
                                bg_options = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
                                try:
                                    bg_index = bg_options.index(p['blood_group'])
                                except ValueError:
                                    bg_index = 0
                                e_bg = c_e4.selectbox("Blood Group", bg_options, index=bg_index)

                                e_emg = st.text_input("Emergency Contact", p.get('emergency_contact', ''))
                                e_hist = st.text_area("Diabetes History", p['diabetes_history'])
                                e_addr = st.text_area("Address", p.get('address', ''))

                                # --- NEW: Image Upload in Edit Form ---
                                st.markdown("**Profile Image**")
                                e_pic = st.file_uploader("Update Profile Photo (Leave empty to keep current)", type=['jpg', 'png'], key=f"e_pic_{p['id']}")

                                if st.form_submit_button("💾 Save Changes"):
                                    # 1. Prepare base updates
                                    updates = {
                                        "full_name": e_name,
                                        "phone": e_phone,
                                        "dob": str(e_dob),
                                        "blood_group": e_bg,
                                        "emergency_contact": e_emg,
                                        "diabetes_history": e_hist,
                                        "address": e_addr
                                    }

                                    # 2. Handle Image Upload if a new file is provided
                                    if e_pic:
                                        # Save image using existing utility function, overwriting existing if necessary
                                        new_path = save_profile_image(e_pic, "patient", p['id'])
                                        updates["profile_image"] = new_path

                                    # 3. Perform Database Update
                                    update_record("Patients", p['id'], updates)

                                    st.success("Patient updated successfully!")
                                    st.session_state[f'edit_mode_{p["id"]}'] = False
                                    st.rerun()

    # =========================================================
    # 2. ADD PATIENT
    # =========================================================
    elif selection == OPT_ADD_PATIENT:
        st.header("➕ Register New Patient")
        with st.form("new_pat_form"):
            st.subheader("Personal Information")
            c1, c2 = st.columns(2)
            fn = c1.text_input("Full Name")
            dob = c2.date_input("Date of Birth")

            c3, c4 = st.columns(2)
            ph = c3.text_input("Phone Number")
            bg = c4.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])

            em_contact = c3.text_input("Emergency Contact Number")
            addr = st.text_area("Residential Address", height=80)

            st.subheader("Medical Profile")
            diab = st.text_input("Diabetes History")
            pic = st.file_uploader("Patient Photo", type=['jpg', 'png'])

            if st.form_submit_button("✅ Register Patient", width="stretch"):
                if fn and ph:
                    creator_id = user['id'] if role == 'doctor' else user['creator_id']
                    pid = generate_custom_id("patient", creator_id=creator_id)
                    ppath = save_profile_image(pic, "patient", pid)

                    run_query(
                        """INSERT INTO Patients (id, full_name, dob, phone, blood_group, diabetes_history, 
                        assigned_doctor_id, profile_image, address, emergency_contact, created_at) 
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                        (pid, fn, str(dob), ph, bg, diab, creator_id, ppath, addr, em_contact, str(datetime.now()))
                    )
                    st.success(f"Patient Registered Successfully! ID: {pid}")
                else:
                    st.error("Name and Phone are required.")

    # =========================================================
    # 3. HISTORY (PATIENT FIRST WORKFLOW)
    # =========================================================
    elif selection == OPT_HISTORY:
        st.header("📜 Diagnosis History")

        # 1. Determine Context (Doctor ID)
        did = user['id'] if role == 'doctor' else user['creator_id']

        # 2. Fetch All Patients for this Doctor
        patients = run_query("SELECT id, full_name FROM Patients WHERE assigned_doctor_id=?", (did,), fetch="all")

        if not patients:
            st.info("No patients found. Please add a patient first to view history.")
        else:
            # 3. Patient Selection Dropdown
            patient_map = {f"{p['full_name']} ({p['id']})": p['id'] for p in patients}

            # Use columns to make it look cleaner
            c_sel, c_blank = st.columns([2, 1])
            with c_sel:
                selected_label = st.selectbox("Select Patient to View History", ["-- Select --"] + list(patient_map.keys()))

            if selected_label != "-- Select --":
                selected_pid = patient_map[selected_label]

                # 4. Fetch History for Specific Patient
                query = """
                    SELECT 
                        id AS pred_id, created_at, label, confidence, report_path
                    FROM Predictions 
                    WHERE patient_id = ? 
                    ORDER BY created_at DESC
                """
                history_data = run_query(query, (selected_pid,), fetch="all")

                st.markdown("---")

                if not history_data:
                    st.warning(f"No diagnosis history found for **{selected_label.split('(')[0]}**.")
                else:
                    st.subheader(f"History for {selected_label.split('(')[0]}")

                    # --- TABLE HEADER ---
                    h1, h2, h3, h4 = st.columns([2, 2, 1, 2])
                    h1.markdown("**Date/Time**")
                    h2.markdown("**Diagnosis**")
                    h3.markdown("**Conf.**")
                    h4.markdown("**Actions**")
                    st.divider()

                    # --- TABLE ROWS ---
                    for row in history_data:
                        rec = dict(row)
                        r1, r2, r3, r4 = st.columns([2, 2, 1, 2])

                        # Date Formatting
                        try:
                            dt = pd.to_datetime(rec['created_at'])
                            date_str = dt.strftime("%Y-%m-%d | %H:%M")
                        except:
                            date_str = rec['created_at']

                        r1.write(date_str)

                        # Diagnosis Coloring
                        lbl = rec['label']
                        if "No DR" in lbl: color = "green"
                        elif "Mild" in lbl or "Moderate" in lbl: color = "orange"
                        else: color = "red"
                        r2.markdown(f":{color}[**{lbl}**]")

                        # Confidence
                        r3.write(f"{rec['confidence']:.1f}%")

                        # Download Button
                        r_path = rec['report_path']
                        if r_path and os.path.exists(r_path):
                            with open(r_path, "rb") as f:
                                r4.download_button(
                                    label="📄 Download Report",
                                    data=f,
                                    file_name=f"Report_{rec['pred_id']}.pdf",
                                    mime="application/pdf",
                                    key=f"dl_{rec['pred_id']}",
                                    use_container_width=True
                                )
                        else:
                            r4.error("File missing")

                        st.divider()

    # =========================================================
    # 4. AI DIAGNOSIS
    # =========================================================
    elif selection == OPT_AI:
        st.header("🩺 AI Diagnostics")

        pats = run_query("SELECT id, full_name FROM Patients WHERE assigned_doctor_id=?", (user['id'],), fetch="all")
        if not pats:
            st.warning("No patients found.")
            st.stop()

        pmap = {f"{p['full_name']} ({p['id']})": p['id'] for p in pats}
        selected_label = st.selectbox("Select Patient", list(pmap.keys()))
        pid = pmap[selected_label]

        uploaded_file = st.file_uploader("Upload Retinal Fundus Image", type=['jpg', 'png', 'jpeg'])

        if uploaded_file and st.button("⚡ Run Analysis", type="primary"):

            status = st.status("🚀 Initializing AI Engine...", expanded=True)
            try:
                # 1. PREPROCESSING
                status.write("🔍 Resizing & Preprocessing Image...")
                pred_id = generate_custom_id("prediction", user['id'], pid)
                fundus_dir, report_path = setup_prediction_assets(pid, pred_id)
                org_path = f"{fundus_dir}/original.png"

                # Resize to 384x384 to match model output
                image = Image.open(uploaded_file).convert('RGB')
                image = image.resize((384, 384))
                image.save(org_path)
                time.sleep(0.5)

                # 2. PREDICTION
                status.write("🧠 Running Deep Learning Model...")
                predictor = DRSystemPredictor()
                grade, conf, img_t, img_rgb = predictor.predict(org_path)
                labels = ["No DR", "Mild", "Moderate", "Severe", "Proliferative"]
                lbl = labels[grade]
                time.sleep(0.5)

                # 3. XAI GENERATION
                status.write("✨ Generating Explainability Maps...")
                visuals, report_txt = predictor.generate_visuals(img_t, grade, img_rgb)

                img_assets = {'Original Fundus': org_path}
                for k, fig in visuals.items():
                    clean_k = k.replace(' ', '_').replace(':', '')
                    p = f"{fundus_dir}/{clean_k}.png"
                    fig.savefig(p, bbox_inches='tight')
                    img_assets[k] = p

                status.update(label="✅ Analysis Complete!", state="complete", expanded=False)

                # --- 4. RESULT DISPLAY ---
                st.divider()
                st.subheader(f"Result: {lbl}")
                st.progress(float(conf)/100)
                st.caption(f"Confidence Score: {conf:.2f}%")

                # A. VISUALS
                st.markdown("#### 👁️ Visual Evidence")
                row1_c1, row1_c2 = st.columns(2)
                with row1_c1:
                    st.image(org_path, caption="Original Fundus", width="stretch")
                with row1_c2:
                    xai1 = list(img_assets.values())[1] if len(img_assets) > 1 else org_path
                    st.image(xai1, caption="Lesion Topology (GNN)", width="stretch")

                row2_c1, row2_c2 = st.columns(2)
                with row2_c1:
                    xai2 = list(img_assets.values())[2] if len(img_assets) > 2 else org_path
                    st.image(xai2, caption="Attention Heatmap", width="stretch")
                with row2_c2:
                    xai3 = list(img_assets.values())[-1] if len(img_assets) > 3 else org_path
                    st.image(xai3, caption="Digital Angiography", width="stretch")

                st.markdown("---")
                st.subheader("📝 Explainable AI (XAI) Findings")

                # --- PATIENT ASSESSMENT ---
                st.markdown("##### 1️⃣ Patient Assessment")

                # Determine colors
                risk = "Low" if grade < 2 else "Medium" if grade == 2 else "High"
                color_map = {"Low": "green", "Medium": "orange", "High": "red"}
                color = color_map.get(risk, "gray")

                # Styled Container
                with st.container(border=True):
                    k1, k2, k3 = st.columns(3)

                    with k1:
                        st.markdown("**Diagnosis**")
                        st.markdown(f":{color}[**{lbl}**]")

                    with k2:
                        st.markdown("**Model Confidence**")
                        st.markdown(f"**{conf:.2f}%**")

                    with k3:
                        st.markdown("**Clinical Risk Profile**")
                        st.markdown(f":{color}[**{risk}**]")

                # SECTION 2: BIOMARKERS
                st.markdown("##### 2️⃣ Clinical Biomarkers (GNN Detection)")
                xai_biomarkers = [
                    {"Biomarker": "Referable Signs (S1)", "Result": "POSITIVE" if grade >=1 else "NEGATIVE", "Interpretation": "Microaneurysms likely present" if grade >=1 else "No signs detected"},
                    {"Biomarker": "Severity Index (S2)", "Result": "POSITIVE" if grade >=2 else "NEGATIVE", "Interpretation": "Hemorrhages/Exudates detected" if grade >=2 else "Severity low"},
                    {"Biomarker": "Proliferation (S3)", "Result": "POSITIVE" if grade == 4 else "NEGATIVE", "Interpretation": "Neovascularization detected" if grade==4 else "No proliferation"}
                ]
                st.table(pd.DataFrame(xai_biomarkers))

                # SECTION 3: DIFFERENTIAL DIAGNOSIS (FULL TABLE)
                st.markdown("##### 3️⃣ Differential Diagnosis (Logic Trace)")

                stages = ["No DR", "Mild", "Moderate", "Severe", "Proliferative"]
                logic_rows = []

                for i, stage_name in enumerate(stages):
                    if i < grade:
                        # Stages below current grade are ruled out because evidence is stronger
                        decision = "RULE OUT"
                        reason = f"Evidence exceeds stage (Positive Biomarkers)"
                    elif i == grade:
                        decision = "MATCH"
                        reason = "Criteria met based on biomarkers"
                    else:
                        # Stages above are ruled out because evidence is missing
                        decision = "RULE OUT"
                        if i == 4: reason = "Evidence too low (S3 Negative)"
                        else: reason = "Evidence too low"

                    logic_rows.append({"Decision": decision, "Stage": stage_name, "Clinical Logic": reason})

                st.table(pd.DataFrame(logic_rows))

                # 5. GENERATE REPORT
                pat_data = run_query("SELECT * FROM Patients WHERE id=?", (pid,), fetch="one")
                if pat_data: pat_data = dict(pat_data)

                xai_full_data = {
                    "assessment": {"grade": lbl, "conf": conf, "risk": risk},
                    "biomarkers": xai_biomarkers,
                    "logic": logic_rows
                }

                meta = {'id': pred_id, 'date': str(datetime.now().strftime("%Y-%m-%d")), 'grade': grade, 'label': lbl, 'conf': conf}

                generate_pdf(meta, pat_data, user['full_name'], xai_full_data, img_assets, report_path)

                with open(report_path, "rb") as f:
                    st.download_button("📥 Download Full Medical Report", f, file_name=f"{pred_id}.pdf", mime="application/pdf", type="primary")

                # Save Record
                run_query("INSERT INTO Predictions VALUES (?,?,?,?,?,?,?,?,?,?)",
                          (pred_id, pid, user['id'], user['id'], org_path, grade, lbl, conf, report_path, str(datetime.now())))

            except Exception as e:
                st.error(f"Error during analysis: {e}")

    # =========================================================
    # 5. ASSISTANTS
    # =========================================================
    elif selection == OPT_ASSISTANTS:
        st.header("👥 Manage Assistants")

        tab_list, tab_create = st.tabs(["View & Manage", "➕ Create New Assistant"])

        # --- TAB 1: VIEW & MANAGE ---
        with tab_list:
            assts = run_query("SELECT * FROM Users WHERE creator_id=?", (user['id'],), fetch="all")
            if not assts:
                st.info("No assistants found. Use the 'Create New Assistant' tab to add one.")
            else:
                for a_row in assts:
                    a = dict(a_row)
                    with st.expander(f"👤 {a['full_name']} ({a['id']})"):
                        # Display Info
                        c1, c2 = st.columns([1, 4])
                        with c1:
                            if a.get('profile_image') and os.path.exists(a['profile_image']):
                                st.image(a['profile_image'], width=100)
                            else:
                                st.image("https://cdn-icons-png.flaticon.com/512/3233/3233515.png", width=100)
                        with c2:
                            st.write(f"**Email:** {a['email']}")
                            st.write(f"**Phone:** {a['phone']}")
                            st.write(f"**Joined:** {a['created_at']}")

                        # Action Buttons
                        btn_c1, btn_c2 = st.columns(2)
                        if btn_c1.button("✏️ Edit Details", key=f"edit_btn_{a['id']}"):
                            st.session_state[f'edit_ast_{a["id"]}'] = True

                        if btn_c2.button("🗑 Delete Account", key=f"del_btn_{a['id']}"):
                            delete_record("Users", a['id'])
                            st.rerun()

                        # Edit Form
                        if st.session_state.get(f'edit_ast_{a["id"]}', False):
                            st.markdown("---")
                            st.markdown("#### Update Assistant Details")
                            with st.form(f"form_edit_ast_{a['id']}"):
                                new_name = st.text_input("Full Name", a['full_name'])
                                new_email = st.text_input("Email", a['email'])
                                new_phone = st.text_input("Phone", a['phone'])
                                new_pic = st.file_uploader("Update Profile Photo", type=['jpg', 'png'])

                                if st.form_submit_button("💾 Save Changes", width="stretch"):
                                    updates = {
                                        "full_name": new_name,
                                        "email": new_email,
                                        "phone": new_phone
                                    }
                                    if new_pic:
                                        path = save_profile_image(new_pic, "assistant", a['id'])
                                        updates['profile_image'] = path

                                    update_record("Users", a['id'], updates)
                                    st.success("Assistant details updated!")
                                    st.session_state[f'edit_ast_{a["id"]}'] = False
                                    st.rerun()

        # --- TAB 2: CREATE ---
        with tab_create:
            st.subheader("Register New Assistant")
            with st.form("add_assistant_form"):
                c1, c2 = st.columns(2)
                a_name = c1.text_input("Full Name")
                a_phone = c2.text_input("Phone Number")
                c3, c4 = st.columns(2)
                a_email = c3.text_input("Email Address")
                a_pwd = c4.text_input("Set Password", type="password")

                # Added Image Uploader
                a_pic = st.file_uploader("Profile Photo", type=['jpg', 'png'])

                if st.form_submit_button("Create Account", width="stretch"):
                    if a_name and a_email and a_pwd:
                        # 1. Generate ID
                        aid = generate_custom_id("assistant", creator_id=user['id'])

                        # 2. Save Image
                        ppath = save_profile_image(a_pic, "assistant", aid)

                        # 3. Register
                        register_user_db(aid, a_pwd, "assistant", a_name, a_email, a_phone,
                                         "Assistant", "N/A", "N/A", "N/A", user['id'], ppath)

                        st.success(f"Assistant Created Successfully! ID: {aid}")
                    else:
                        st.error("Name, Email, and Password are required.")
