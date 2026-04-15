import os
import shutil

# --- DIRECTORY MANAGER ---
def init_storage_structure():
    """Creates the base skeleton if missing"""
    base_paths = [
        "storage/reports",
        "storage/profiles/doctor",
        "storage/profiles/assistant",
        "storage/profiles/patient",
        "storage/fundus_images"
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
    Creates specific folders for a new prediction session.
    Returns: (fundus_folder_path, report_file_path)
    """
    # 1. Fundus Image Directory: storage/fundus_images/<patient_id>/<prediction_id>/
    fundus_dir = f"storage/fundus_images/{patient_id}/{prediction_id}"
    os.makedirs(fundus_dir, exist_ok=True)

    # 2. Report Directory: storage/reports/<patient_id>/
    report_dir = f"storage/reports/{patient_id}"
    os.makedirs(report_dir, exist_ok=True)

    # 3. Define Report Path
    report_path = f"{report_dir}/{prediction_id}.pdf"

    return fundus_dir, report_path
