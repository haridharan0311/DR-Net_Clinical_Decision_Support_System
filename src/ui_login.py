import streamlit as st
from src.auth import verify_login

def render_login():
    st.markdown("""
    <style>
        .block-container { padding: 0 !important; display: flex; align-items: center; justify-content: center; min-height: 100vh; }
        div[data-testid="stVerticalBlock"] { width: 100%; max-width: 450px; }
    </style>
    """, unsafe_allow_html=True)

    with st.form("Login_Form"):
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2: st.image("https://cdn-icons-png.flaticon.com/512/3063/3063176.png", width=70)

        st.markdown("<h2 style='text-align: center; margin: 0; color: #58A6FF;'>DR-Net AI</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #8b949e; font-size: 0.9rem; margin-bottom: 30px;'>Secure Clinical Access Portal</p>", unsafe_allow_html=True)

        # Generic Placeholder for security
        st.text_input("User ID", placeholder="e.g. DOC-240101-0001", key="login_id_input")
        st.text_input("Password", type="password", placeholder="••••••••", key="login_pass_input")

        st.markdown("<br>", unsafe_allow_html=True)

        if st.form_submit_button("Access System"):
            uid = st.session_state.get("login_id_input")
            pwd = st.session_state.get("login_pass_input")
            user = verify_login(uid, pwd)
            if user:
                st.session_state['user'] = user
                st.rerun()
            else:
                st.error("Invalid Credentials")

