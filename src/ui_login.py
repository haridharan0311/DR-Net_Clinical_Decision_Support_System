import streamlit as st
from src.auth import verify_login

def render_login():
    st.markdown("""
    <style>
        .block-container { 
            padding: 0 !important; 
            max-width: 100% !important;
            display: flex; 
            align-items: center; 
            justify-content: center; 
            min-height: 100vh;
            background: linear-gradient(135deg, #080a0f 0%, #0d1117 100%);
        }
        div[data-testid="stForm"] { 
            width: 100%; 
            max-width: 420px; 
            margin: auto;
            border: 1px solid rgba(0, 245, 255, 0.15) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    with st.form("Login_Form"):
        st.markdown("""
            <div style='text-align: center; margin-bottom: 20px;'>
                <img src="https://cdn-icons-png.flaticon.com/512/3063/3063176.png" width="80">
                <h1 style='margin: 10px 0 0 0; color: #00f5ff; font-size: 2.2rem;'>DR-Net AI</h1>
                <p style='color: #8b949e; font-size: 1rem;'>Clinical Decision Support System</p>
            </div>
        """, unsafe_allow_html=True)
        
        # Security Prompt
        st.markdown("<p style='text-align: center; color: #58A6FF; font-weight: 500;'>SECURE ACCESS REQUIRED</p>", unsafe_allow_html=True)

        # Inputs
        uid = st.text_input("User ID", placeholder="Enter ID (e.g. DOC-xxx)", label_visibility="collapsed")
        pwd = st.text_input("Password", type="password", placeholder="Enter Password", label_visibility="collapsed")

        st.markdown("<br>", unsafe_allow_html=True)

        if st.form_submit_button("Access System", width="stretch", type="primary"):
            if uid and pwd:
                user = verify_login(uid, pwd)
                if user:
                    st.session_state['user'] = user
                    st.rerun()
                else:
                    st.error("Invalid Credentials. Please check your ID and Password.")
            else:
                st.warning("Please enter both User ID and Password.")

