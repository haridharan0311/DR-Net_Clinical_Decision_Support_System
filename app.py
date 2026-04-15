import streamlit as st
from src.database_mgr import init_db
from src.auth import verify_login
from src.ui_login import render_login
from src.ui_admin import render_admin_dashboard
from src.ui_clinical import render_clinical_dashboard
from src.utils import init_storage_structure
import os

# CONFIG
st.set_page_config(page_title="DR-Net Clinical AI", layout="wide", page_icon="🏥")

# LOAD CSS
if os.path.exists("assets/style.css"):
    with open("assets/style.css", encoding="utf-8") as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# INIT
init_db()
init_storage_structure()

if 'user' not in st.session_state: st.session_state['user'] = None

# --- MAIN ROUTER ---
if st.session_state['user']:
    user = st.session_state['user']
    role = user['role']

    # --- SIDEBAR PROFILE (UPDATED) ---
    with st.sidebar:
        # 1. PROFILE IMAGE LOGIC
        # Check if user has a profile image and if the file actually exists
        if user.get('profile_image') and os.path.exists(user['profile_image']):
            st.image(user['profile_image'], width=100)
        else:
            # Fallback Icon
            st.image("https://cdn-icons-png.flaticon.com/512/3774/3774299.png", width=80)

        # 2. DOCTOR/USER DETAILS
        st.markdown(f"### {user['full_name']}")

        # Show Specialization (Doctors usually have this)
        if user.get('specialization'):
            st.markdown(f"**{user['specialization']}**")

        st.caption(f"ID: {user['id']}")
        st.markdown("---")

        # Logout Button
        if st.button("🚪 Logout", width="stretch"):
            st.session_state['user'] = None
            st.rerun()

    # --- DASHBOARD RENDER ---
    if role == 'admin':
        render_admin_dashboard()
    else:
        # Pass the full user object, not just the role
        render_clinical_dashboard(user)

else:
    render_login()

