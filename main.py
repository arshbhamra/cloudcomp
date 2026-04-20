import streamlit as st
from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
import datetime

# --- CONFIGURATION ---
# Replace with your actual string from the Azure Portal
CONN_STR = "PASTE_YOUR_CONNECTION_STRING_HERE"
CONTAINER_NAME = "vault"
STORAGE_LIMIT_GB = 5

# --- AZURE SETUP ---
try:
    blob_service_client = BlobServiceClient.from_connection_string(CONN_STR)
    container_client = blob_service_client.get_container_client(CONTAINER_NAME)
except Exception:
    st.error("Invalid Connection String. Update it in app.py")

# --- CUSTOM CSS (The "Batman" Dark Theme) ---
st.markdown("""
    <style>
    .stApp {
        background-color: #0e1117;
        color: #ffffff;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        background-color: #262730;
        color: #00d4ff;
        border: 1px solid #00d4ff;
    }
    .stButton>button:hover {
        background-color: #00d4ff;
        color: #000000;
    }
    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #7928ca, #00d4ff);
    }
    .download-btn {
        display: block;
        width: 100%;
        text-align: center;
        background-color: #1a1a1a;
        color: #00d4ff;
        padding: 8px;
        border-radius: 5px;
        border: 1px solid #00d4ff;
        text-decoration: none;
        font-size: 14px;
    }
    .download-btn:hover {
        background-color: #00d4ff;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

# --- FUNCTIONS ---
def get_download_link(blob_name):
    """Generates a secure 1-hour link for downloading"""
    sas_token = generate_blob_sas(
        account_name=blob_service_client.account_name,
        container_name=CONTAINER_NAME,
        blob_name=blob_name,
        account_key=blob_service_client.credential.account_key,
        permission=BlobSasPermissions(read=True),
        expiry=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    )
    return f"https://{blob_service_client.account_name}.blob.core.windows.net/{CONTAINER_NAME}/{blob_name}?{sas_token}"

# --- APP UI ---
st.title("🌌 SonicVault: Cloud Storage")

# Storage Calculation
try:
    blobs = list(container_client.list_blobs())
    used_bytes = sum(b.size for b in blobs)
    used_gb = used_bytes / (1024**3)
    limit_bytes = STORAGE_LIMIT_GB * (1024**3)
except:
    st.warning("Could not connect to Azure. Check your internet or Connection String.")
    st.stop()

# Sidebar Quota Tracker
st.sidebar.title("📊 Usage")
usage_ratio = min(used_bytes / limit_bytes, 1.0)
st.sidebar.progress(usage_ratio)
st.sidebar.write(f"**{used_gb:.4f} GB** of {STORAGE_LIMIT_GB} GB used")

# Main Interface Tabs
tab_up, tab_view = st.tabs(["📤 Upload New File", "📁 View & Download"])

with tab_up:
    st.subheader("Cloud Upload")
    uploaded_file = st.file_uploader("Select a file", label_visibility="collapsed")
    
    if uploaded_file:
        if (used_bytes + uploaded_file.size) > limit_bytes:
            st.error("Upload failed: You have reached your 5GB limit.")
        else:
            if st.button("🚀 Start Upload"):
                with st.spinner("Uploading to Central India Data Center..."):
                    blob_client = container_client.get_blob_client(uploaded_file.name)
                    blob_client.upload_blob(uploaded_file, overwrite=True)
                    st.success(f"Successfully saved: {uploaded_file.name}")
                    st.rerun()

with tab_view:
    st.subheader("Stored Resources")
    if not blobs:
        st.info("No files found in the vault.")
    else:
        for blob in blobs:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                col1.write(f"📄 {blob.name}")
                
                # Download
                url = get_download_link(blob.name)
                col2.markdown(f'<a href="{url}" target="_blank" class="download-btn">Download</a>', unsafe_allow_html=True)
                
                # Delete
                if col3.button("Delete", key=blob.name):
                    container_client.delete_blob(blob.name)
                    st.rerun()
            st.divider()
