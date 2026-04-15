import streamlit as st
from src.database_mgr import run_query, update_record, delete_record
from src.auth import generate_custom_id, register_user_db
from src.utils import save_profile_image
import pandas as pd

def render_admin_dashboard():
    # --- SIDEBAR NAVIGATION ---
    page = st.sidebar.radio("Go to:", ["📊 System Overview", "👨‍⚕️ Manage Doctors"], index=0)

    # ==============================
    # PAGE 1: SYSTEM OVERVIEW
    # ==============================
    if page == "📊 System Overview":
        st.title("🏥 Hospital Analytics")
        st.markdown("### Live System Status")

        # Fetch stats
        n_docs = run_query("SELECT count(*) FROM Users WHERE role='doctor'", fetch="one")[0]
        n_assts = run_query("SELECT count(*) FROM Users WHERE role='assistant'", fetch="one")[0]
        n_pats = run_query("SELECT count(*) FROM Patients", fetch="one")[0]
        n_preds = run_query("SELECT count(*) FROM Predictions", fetch="one")[0]

        # Display Metrics
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Doctors Active", n_docs)
        c2.metric("Assistants", n_assts)
        c3.metric("Patients", n_pats)
        c4.metric("AI Diagnoses", n_preds)

        st.markdown("---")
        if n_docs == 0:
            st.info("👋 Welcome! The system is fresh. Go to **Manage Doctors** to create your first doctor account.")
        else:
            st.success(f"✅ System Operational. {n_docs} Doctors are currently active.")

    # ==============================
    # PAGE 2: MANAGE DOCTORS
    # ==============================
    elif page == "👨‍⚕️ Manage Doctors":
        st.title("👨‍⚕️ Medical Staff Management")

        tab_list, tab_add = st.tabs(["📂 Doctor Directory", "➕ Register New Doctor"])

        # --- TAB A: VIEW / EDIT DOCTORS ---
        with tab_list:
            docs = run_query("SELECT * FROM Users WHERE role='doctor'", fetch="all")

            if not docs:
                st.warning("No doctors found.")
            else:
                doc_map = {f"{d['full_name']} ({d['id']})": d for d in docs}
                sel_doc_key = st.selectbox("Select Doctor to View", ["-- Select --"] + list(doc_map.keys()))

                if sel_doc_key != "-- Select --":
                    # FIX: Convert sqlite3.Row to dict to use .get()
                    doc = dict(doc_map[sel_doc_key])

                    st.markdown("---")

                    # --- 1. PROFILE HEADER VIEW ---
                    c_img, c_info = st.columns([1, 4])
                    with c_img:
                        if doc.get('profile_image'):
                            st.image(doc['profile_image'], width=130)
                        else:
                            st.info("No Photo")

                    with c_info:
                        st.subheader(doc['full_name'])
                        st.caption(f"ID: {doc['id']} | License: {doc['license_id']}")

                        st.markdown(f"**Specialization:** {doc['specialization']}")
                        st.markdown(f"**Qualification:** {doc.get('qualification', 'N/A')}")

                        st.text(f"📧 {doc['email']}  |  📞 {doc['phone']}")

                    if doc.get('address'):
                        st.markdown(f"**🏠 Address:** {doc['address']}")

                    # --- 2. ACTION TABS ---
                    st.markdown("### ⚙️ Actions")
                    t1, t2, t3, t4 = st.tabs(["📊 Performance", "👥 Assigned Patients", "🧑‍⚕️ Assistants", "✏️ Edit Profile"])

                    # Tab 1: Performance Stats
                    with t1:
                        p_count = run_query("SELECT count(*) FROM Patients WHERE assigned_doctor_id=?", (doc['id'],), fetch="one")[0]
                        s_count = run_query("SELECT count(*) FROM Predictions WHERE doctor_id=?", (doc['id'],), fetch="one")[0]
                        a_count = run_query("SELECT count(*) FROM Users WHERE creator_id=?", (doc['id'],), fetch="one")[0]

                        k1, k2, k3 = st.columns(3)
                        k1.metric("Patients Managed", p_count)
                        k2.metric("Total AI Scans", s_count)
                        k3.metric("Assistants Hired", a_count)

                    # Tab 2: Patients List
                    with t2:
                        pats = run_query("SELECT * FROM Patients WHERE assigned_doctor_id=?", (doc['id'],), fetch="all")
                        if pats:
                            df = pd.DataFrame(pats, columns=['id','name','dob','gender','phone','blood','diabetes','emergency','addr','doc_id','creator','img','date'])
                            st.dataframe(df[['id', 'name', 'phone', 'blood']], width="stretch", hide_index=True)
                        else:
                            st.info("No patients assigned.")

                    # Tab 3: Assistants List
                    with t3:
                        assts = run_query("SELECT * FROM Users WHERE creator_id=?", (doc['id'],), fetch="all")
                        if assts:
                            for a in assts:
                                st.success(f"👤 **{a['full_name']}** (ID: {a['id']})")
                        else:
                            st.warning("No assistants currently working under this doctor.")

                    # Tab 4: Edit Profile (UPDATED WITH PASSWORD RESET)
                    with t4:
                        st.markdown("#### Update Doctor Details")
                        with st.form("edit_doc_full"):

                            # Section A: Profile Image
                            new_pic = st.file_uploader("Change Profile Photo", type=['jpg', 'png'])

                            # Section B: Professional Info
                            st.markdown("**Professional Info**")
                            c_e1, c_e2 = st.columns(2)
                            new_name = c_e1.text_input("Full Name", value=doc['full_name'])
                            new_spec = c_e2.text_input("Specialization", value=doc['specialization'])

                            c_e3, c_e4 = st.columns(2)
                            val_qual = doc.get('qualification', '')
                            new_qual = c_e3.text_input("Qualification", value=val_qual)

                            st.text_input("License ID (Read-Only)", value=doc['license_id'], disabled=True)

                            # Section C: Contact Info
                            st.markdown("**Contact Details**")
                            c_e5, c_e6 = st.columns(2)
                            new_email = c_e5.text_input("Email", value=doc['email'])
                            new_phone = c_e6.text_input("Phone", value=doc['phone'])

                            val_addr = doc.get('address', '')
                            new_addr = st.text_area("Residential Address", value=val_addr, height=80)

                            # Section D: Security (ADDED BACK)
                            st.markdown("**Security**")
                            new_pwd = st.text_input("Reset Password", type="password", placeholder="Leave blank to keep current password")

                            st.markdown("---")
                            if st.form_submit_button("💾 Save Changes", width="stretch"):
                                # 1. Prepare Update Dictionary
                                updates = {
                                    "full_name": new_name,
                                    "specialization": new_spec,
                                    "qualification": new_qual,
                                    "email": new_email,
                                    "phone": new_phone,
                                    "address": new_addr
                                }

                                # 2. Handle Image Upload
                                if new_pic:
                                    new_path = save_profile_image(new_pic, "doctor", doc['id'])
                                    updates["profile_image"] = new_path

                                # 3. Handle Password Reset
                                if new_pwd:
                                    updates["password"] = new_pwd

                                # 4. Update Database
                                update_record("Users", doc['id'], updates)
                                st.success("Doctor profile (and password) updated successfully!")
                                st.rerun()

                        # Delete Button
                        st.markdown("")
                        if st.button("🚨 DELETE DOCTOR ACCOUNT", type="primary"):
                            delete_record("Users", doc['id'])
                            st.error("Account Deleted.")
                            st.rerun()

        # --- TAB B: REGISTER NEW DOCTOR ---
        with tab_add:
            st.markdown("### Create New Doctor Account")
            with st.form("create_doc_form"):
                st.markdown("#### 1. Professional Information")
                c1, c2 = st.columns(2)
                name = c1.text_input("Full Name", placeholder="Dr. First Last")
                spec = c2.text_input("Specialization", placeholder="e.g. Ophthalmology")
                qual = c1.text_input("Qualification", placeholder="e.g. MBBS, MD")
                lic = c2.text_input("License ID", placeholder="Medical License #")

                st.markdown("#### 2. Contact & Login")
                c3, c4 = st.columns(2)
                phone = c3.text_input("Phone Number")
                email = c4.text_input("Email Address")
                addr = st.text_area("Residential Address", height=80)

                st.markdown("#### 3. Security")
                c5, c6 = st.columns(2)
                pwd = c5.text_input("Set Login Password", type="password")
                pic = c6.file_uploader("Profile Photo", type=['jpg','png'])

                st.markdown("---")
                if st.form_submit_button("✅ Register Doctor", width="stretch"):
                    if name and pwd and lic:
                        nid = generate_custom_id("doctor")
                        ppath = save_profile_image(pic, "doctor", nid)
                        register_user_db(nid, pwd, "doctor", name, email, phone, spec, qual, lic, addr, "SYSTEM", ppath)
                        st.success(f"Doctor Registered Successfully! ID: {nid}")
                    else:
                        st.error("Name, Password, and License ID are required.")


