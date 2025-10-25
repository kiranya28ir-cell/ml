
import streamlit as st
import requests
import pandas as pd
import os
from datetime import datetime
from io import BytesIO
import json

st.set_page_config(
    page_title="Document Verification System",
    layout="wide",
    page_icon="🛡️"
)

# Configuration
FASTAPI_URL = os.environ.get('FASTAPI_URL', 'http://localhost:8000')
API_ENDPOINT = f"{FASTAPI_URL}/verify-document/"
LOGS_ENDPOINT = f"{FASTAPI_URL}/logs/"

# Custom CSS
st.markdown("""
<style>
.big-font {font-size:20px !important; font-weight: bold;}
.metric-card {
    background-color: #f0f2f6;
    padding: 20px;
    border-radius: 10px;
    margin: 10px 0;
}
</style>
""", unsafe_allow_html=True)

# Header
st.title("🛡️ AI-Powered Document Verification System")
st.markdown("**Real-time Forgery Detection | Multi-language OCR | Blockchain-ready Audit Logs**")

# Check API health
try:
    health = requests.get(f"{FASTAPI_URL}/health", timeout=3).json()
    st.success(f"✅ Connected to API | Model: {'Loaded' if health.get('model_loaded') else 'Not Loaded'}")
except:
    st.error("❌ Cannot connect to backend API")
    st.stop()

# Main Layout
col_upload, col_results = st.columns([1, 2])

# LEFT: Upload Section
with col_upload:
    st.header("📤 Upload Document")

    uploaded_file = st.file_uploader(
        "Select Aadhaar/PAN/ID Card",
        type=['jpg', 'jpeg', 'png'],
        help="Upload clear, well-lit image"
    )

    if uploaded_file:
        st.image(uploaded_file, caption="Uploaded Document", use_column_width=True)

    lang = st.selectbox("🌐 Language", ['Hindi (hin)', 'English (eng)', 'Tamil (tam)'])
    user_type = st.radio("👤 User Type", ['Standard', 'Premium'])
    attempt = st.number_input("🔢 Attempt #", 1, 10, 1)

    verify_btn = st.button(
        "🔍 Verify Document",
        type="primary",
        disabled=uploaded_file is None,
        use_container_width=True
    )

# RIGHT: Results Section
with col_results:
    st.header("📊 Verification Results")

    if verify_btn and uploaded_file:
        with st.spinner("🔄 Analyzing document..."):
            # Prepare request
            files = {'document_image': (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
            data = {
                'regional_language': lang.split('(')[1].strip(')'),
                'user_type': user_type,
                'login_timestamp': datetime.now().isoformat(),
                'attempt_number': attempt,
                'user_ip': '127.0.0.1'
            }

            # Call API
            try:
                response = requests.post(API_ENDPOINT, files=files, data=data, timeout=30)
                response.raise_for_status()
                result = response.json()

                st.session_state['last_result'] = result
                st.success("✅ Verification Complete!")

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                st.stop()

    # Display results
    if 'last_result' in st.session_state:
        res = st.session_state['last_result']['result']

        # Status Badge
        status_color = {
            'VERIFIED': 'green',
            'REVIEW_REQUIRED': 'orange',
            'REJECTED': 'red'
        }.get(res['status'], 'gray')

        st.markdown(f"<h2 style='color: {status_color};'>Status: {res['status']}</h2>",
                   unsafe_allow_html=True)

        # Metrics
        col1, col2, col3 = st.columns(3)
        col1.metric("🎯 YOLO Score", f"{res['yolo_score']:.2%}")
        col2.metric("🔐 Authenticity", f"{res['authenticity_score']:.0f}%")
        col3.metric("🆔 ID Found", "Yes" if res['extracted_id'] else "No")

        # Warnings
        if res['warnings']:
            st.error("**⚠️ Security Alerts:**")
            for warning in res['warnings']:
                st.markdown(f"- {warning}")

        # Details
        with st.expander("📄 Full OCR Text"):
            st.text(res['extracted_text'])

        with st.expander("🔬 Forgery Analysis"):
            st.write(f"**ELA Variance:** {res['ela_variance']:.2f}")
            st.write(f"**Noise Suspicious:** {'Yes' if res['noise_suspicious'] else 'No'}")
    else:
        st.info("👈 Upload a document to start verification")

# Footer: Audit Logs
st.divider()
st.header("📋 Recent Verifications")

if st.button("🔄 Refresh Logs"):
    st.cache_data.clear()

@st.cache_data(ttl=30)
def load_logs():
    try:
        response = requests.get(LOGS_ENDPOINT, timeout=5)
        return pd.DataFrame(response.json()['logs'])
    except:
        return pd.DataFrame()

df = load_logs()

if not df.empty:
    st.dataframe(
        df[['timestamp', 'filename', 'status', 'authenticity_score', 'extracted_id']].head(20),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No logs available yet")
