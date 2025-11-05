import streamlit as st
import requests
import random
import time
import json

# --- Page Configuration ---
st.set_page_config(
    page_title="WaterWatch Simulator",
    page_icon="📡",
    layout="centered",
)

# --- App State ---
if "running_job" not in st.session_state:
    st.session_state.running_job = None  # None, 'plain', 'tap', 'salt'
if "last_sent" not in st.session_state:
    st.session_state.last_sent = ""
if "last_status" not in st.session_state:
    st.session_state.last_status = ""


# --- Data Generation Functions ---

def get_plain_water_tds():
    """TDS Range: 2.0 to 5.0"""
    return random.uniform(2.0, 5.0)

def get_tap_water_tds():
    """TDS Range: 32.0 to 36.0"""
    return random.uniform(32.0, 36.0)

def get_salt_water_tds():
    """TDS Range: 500.0 to 560.0"""
    return random.uniform(500.0, 560.0)

# Map job names to functions
JOB_FUNCTIONS = {
    "plain": ("Plain Water", get_plain_water_tds),
    "tap": ("Tap Water", get_tap_water_tds),
    "salt": ("Salt Water", get_salt_water_tds),
}

# --- Ingest Function ---
def send_ingest_data(url: str, api_key: str, device_id: str, tds_value: float):
    """Sends a single reading to the Flask app's /ingest endpoint"""
    
    # Generate other dummy data
    voltage = random.uniform(2.5, 4.8)
    raw = int(tds_value * random.uniform(1.8, 2.2))
    
    payload = {
        "device_id": device_id,
        "tds": tds_value,
        "voltage": voltage,
        "raw": raw
    }
    
    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=5)
        
        if response.status_code == 200:
            status_msg = f"✅ OK ({response.status_code})"
            st.session_state.last_status = "success"
        else:
            status_msg = f"❌ Error ({response.status_code})"
            st.session_state.last_status = "error"
            
        st.session_state.last_sent = f"Sent: **{tds_value:.1f} ppm** |  Response: {status_msg}"
        
    except requests.exceptions.ConnectionError:
        st.session_state.last_status = "error"
        st.session_state.last_sent = f"❌ **Connection Error!** Is the Flask app running at that URL?"
    except Exception as e:
        st.session_state.last_status = "error"
        st.session_state.last_sent = f"❌ An error occurred: {e}"


# --- Button Click Handlers ---
def start_job(job_name: str):
    st.session_state.running_job = job_name
    st.session_state.last_sent = f"Starting {JOB_FUNCTIONS[job_name][0]} simulation..."
    st.session_state.last_status = "info"

def stop_job():
    if st.session_state.running_job:
        job_name = st.session_state.running_job
        st.session_state.last_sent = f"Simulation for {JOB_FUNCTIONS[job_name][0]} stopped."
    else:
        st.session_state.last_sent = "No simulation running."
    st.session_state.running_job = None
    st.session_state.last_status = "info"


# --- Main UI ---
st.title("📡 WaterWatch Device Simulator")
st.caption("This app simulates a device sending data to your Flask dashboard.")

is_running = st.session_state.running_job is not None

# --- Configuration (Hard-coded) ---
# Values from the .env file
target_url = "http://localhost:5000/ingest"
api_key = "flaskapp-tdsvalue"

st.info(f"Targeting Flask App: `{target_url}`", icon="🎯")

# Keep Device ID configurable
device_id = st.text_input(
    "Device ID",
    "device-1",
    help="The `device_id` to simulate."
)

st.divider()

# --- Controls ---
st.subheader("Simulation Controls")

col1, col2, col3 = st.columns(3, gap="medium")

with col1:
    st.markdown("##### 💧 Plain Water")
    st.markdown("*(2.0 - 5.0 ppm)*")
    st.button(
        "Start", 
        on_click=start_job, 
        args=("plain",), 
        key="start_plain", 
        disabled=is_running,
        use_container_width=True
    )

with col2:
    st.markdown("##### 🚰 Tap Water")
    st.markdown("*(32.0 - 36.0 ppm)*")
    st.button(
        "Start", 
        on_click=start_job, 
        args=("tap",), 
        key="start_tap", 
        disabled=is_running,
        use_container_width=True
    )

with col3:
    st.markdown("##### 🧂 Salt Water")
    st.markdown("*(500.0 - 560.0 ppm)*")
    st.button(
        "Start", 
        on_click=start_job, 
        args=("salt",), 
        key="start_salt", 
        disabled=is_running,
        use_container_width=True
    )

if is_running:
    st.button(
        "⏹️ Stop Simulation", 
        on_click=stop_job, 
        use_container_width=True, 
        type="primary"
    )

# --- Status Display ---
if st.session_state.last_sent:
    if st.session_state.last_status == "success":
        st.success(st.session_state.last_sent, icon="📡")
    elif st.session_state.last_status == "error":
        st.error(st.session_state.last_sent, icon="🔥")
    else:
        st.info(st.session_state.last_sent, icon="ℹ️")


# --- Main Loop Logic ---
if st.session_state.running_job:
    # 1. Get the correct generator function
    job_name = st.session_state.running_job
    job_title, generator_func = JOB_FUNCTIONS[job_name]
    
    # 2. Generate the data
    tds = generator_func()
    
    # 3. Send the data
    with st.spinner(f"Sending next {job_title} reading..."):
        send_ingest_data(target_url, api_key, device_id, tds)
    
    # 4. Wait and rerun
    time.sleep(1.5)  # Send one reading every 1.5 seconds
    st.rerun()