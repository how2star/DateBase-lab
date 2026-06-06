"""Database backup and restore utility."""
import subprocess
import os
import sys
from datetime import datetime
from config import Config

BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups')
os.makedirs(BACKUP_DIR, exist_ok=True)


def backup():
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"library_db_backup_{timestamp}.sql"
    filepath = os.path.join(BACKUP_DIR, filename)

    cmd = [
        'mysqldump',
        f'-h{Config.MYSQL_HOST}',
        f'-P{Config.MYSQL_PORT}',
        f'-u{Config.MYSQL_USER}',
        f'-p{Config.MYSQL_PASSWORD}',
        '--databases', Config.MYSQL_DB,
        '--result-file', filepath,
    ]

    print(f"Backing up database to {filepath}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        size = os.path.getsize(filepath)
        print(f"Backup successful! File size: {size / 1024:.1f} KB")
    else:
        print(f"Backup failed: {result.stderr}")
    return filepath


def restore(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    cmd = [
        'mysql',
        f'-h{Config.MYSQL_HOST}',
        f'-P{Config.MYSQL_PORT}',
        f'-u{Config.MYSQL_USER}',
        f'-p{Config.MYSQL_PASSWORD}',
    ]

    print(f"Restoring from {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        result = subprocess.run(cmd, stdin=f, capture_output=True, text=True)
    if result.returncode == 0:
        print("Restore successful!")
    else:
        print(f"Restore failed: {result.stderr}")


def list_backups():
    files = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith('.sql')])
    if not files:
        print("No backups found.")
        return
    for f in files:
        path = os.path.join(BACKUP_DIR, f)
        size = os.path.getsize(path) / 1024
        print(f"  {f}  ({size:.1f} KB)")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python backup_db.py [backup|restore|list] [filepath]")
        sys.exit(1)

    action = sys.argv[1]
    if action == 'backup':
        backup()
    elif action == 'restore':
        if len(sys.argv) < 3:
            print("Usage: python backup_db.py restore <filepath>")
            sys.exit(1)
        restore(sys.argv[2])
    elif action == 'list':
        list_backups()
    else:
        print(f"Unknown action: {action}")
