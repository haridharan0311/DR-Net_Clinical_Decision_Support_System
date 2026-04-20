import sqlite3
import os
import shutil

DB_PATH = "database/dr_system.db"
FUNDUS_FOLDER = "storage/fundus_images"

def cleanup():
    # 1. Nullify image_path in DB
    if os.path.exists(DB_PATH):
        print(f"Cleaning up database: {DB_PATH}")
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE Predictions SET image_path = NULL")
        conn.commit()
        conn.close()
        print("Database image paths nullified.")

    # 2. Delete the fundus folder
    if os.path.exists(FUNDUS_FOLDER):
        print(f"Deleting legacy image folder: {FUNDUS_FOLDER}")
        shutil.rmtree(FUNDUS_FOLDER)
        print("Folder deleted.")
    else:
        print("Folder already gone or non-existent.")

if __name__ == "__main__":
    cleanup()
