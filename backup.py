import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "private", "prj_coffee.db")
BACKUP_FOLDER = os.path.join(BASE_DIR, "backups")

def backup_database():

    os.makedirs(BACKUP_FOLDER, exist_ok=True)

    backup_name = datetime.now().strftime(
        "coffee_backup_%Y%m%d_%H%M%S.db"
    )

    backup_path = os.path.join(BACKUP_FOLDER, backup_name)

    source = sqlite3.connect(DB_PATH)
    destination = sqlite3.connect(backup_path)

    try:
        source.backup(destination)
        return True, backup_name

    except sqlite3.Error as e:
        return False, str(e)

    finally:
        destination.close()
        source.close()