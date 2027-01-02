import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "bugsense.db"
BACKUP_DIR = ROOT / "backups"

APP_DATA = Path(os.environ.get(
    "APPDATA",
    Path.home() / "AppData" / "Roaming"
))

KEY_DIR = APP_DATA / "BugSense"
KEY_PATH = KEY_DIR / "backup.key"


def get_encryption_key():
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    if not KEY_PATH.exists():
        key = Fernet.generate_key()
        with open(KEY_PATH, "xb") as key_file:
            key_file.write(key)
    else:
        key = KEY_PATH.read_bytes()

    return key


def create_backup():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    key = get_encryption_key()
    cipher = Fernet(key)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"bugsense_{timestamp}.enc"

    with sqlite3.connect(DB_PATH) as source:
        with sqlite3.connect(":memory:") as destination:
            source.backup(destination)
            backup_data = destination.serialize()

    encrypted_data = cipher.encrypt(backup_data)
    backup_path.write_bytes(encrypted_data)

    # Remove old unencrypted backups after successful encryption.
    for old_backup in BACKUP_DIR.glob("bugsense_*.db"):
        old_backup.unlink()

    # Keep encrypted backups for 14 days.
    cutoff = datetime.now() - timedelta(days=14)

    for backup in BACKUP_DIR.glob("bugsense_*.enc"):
        modified = datetime.fromtimestamp(backup.stat().st_mtime)

        if modified < cutoff:
            backup.unlink()

    print(f"Encrypted backup created: {backup_path}")
    print("Backup encryption: enabled")
    print("Old backups (older than 14 days) cleaned up.")


if __name__ == "__main__":
    create_backup()
