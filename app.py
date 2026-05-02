import streamlit as st
from src.database_mgr import init_db
from src.auth import verify_login
from src.ui_login import render_login
from src.ui_admin import render_admin_dashboard
from src.ui_clinical import render_clinical_dashboard
from src.utils import init_storage_structure, get_image_base64
import os

# CONFIGURATION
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

    # --- SIDEBAR PROFILE ---
    with st.sidebar:
        # Resolve profile image (Base64 for HTML compatibility)
        raw_path = user.get('profile_image')
        b64_img = get_image_base64(raw_path)
        img_src = b64_img if b64_img else 'https://cdn-icons-png.flaticon.com/512/3774/3774299.png'
        
        st.markdown(f"""
            <div class="sidebar-profile">
                <img src="{img_src}" 
                     style="width: 80px; height: 80px; border-radius: 50%; border: 2px solid #00f5ff; padding: 3px; object-fit: cover;">
                <h3 style='margin: 10px 0 0 0; color: #fff;'>{user['full_name']}</h3>
                <p style='margin: 0; color: #00f5ff; font-size: 0.9rem;'>{user.get('specialization', 'Medical Staff')}</p>
                <p style='margin: 0; color: #8b949e; font-size: 0.8rem;'>ID: {user['id']}</p>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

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

