import os
import shutil
import base64

# --- IMAGE TOOLS ---
def get_image_base64(file_path):
    """Encodes a local image to base64 for use in HTML tags."""
    if not file_path or not os.path.exists(file_path):
        return None
    try:
        with open(file_path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
            ext = file_path.split(".")[-1]
            return f"data:image/{ext};base64,{data}"
    except Exception:
        return None

# --- DIRECTORY MANAGER ---
def init_storage_structure():
    """Creates the base skeleton if missing"""
    base_paths = [
        "storage/reports",
        "storage/profiles/doctor",
        "storage/profiles/assistant",
        "storage/profiles/patient"
    ]
    for path in base_paths:
        os.makedirs(path, exist_ok=True)

def save_profile_image(file, role, user_id):
    """
    Saves profile pic to: storage/profiles/<role>/<user_id>.<ext>
    """
    if file is None: return None

    # 1. Determine Directory
    save_dir = f"storage/profiles/{role}"
    os.makedirs(save_dir, exist_ok=True)

    # 2. Determine Filename (clean extension)
    ext = file.name.split('.')[-1]
    file_path = f"{save_dir}/{user_id}.{ext}"

    # 3. Save
    with open(file_path, "wb") as f:
        f.write(file.getbuffer())

    return file_path

def setup_prediction_assets(patient_id, prediction_id):
    """
    Returns the persistent report file path.
    Image folders are now managed via tempfile.TemporaryDirectory in the UI.
    """
    # Report Directory: storage/reports/<patient_id>/
    report_dir = f"storage/reports/{patient_id}"
    os.makedirs(report_dir, exist_ok=True)

    # Define Report Path
    report_path = f"{report_dir}/{prediction_id}.pdf"
    
    return report_path
