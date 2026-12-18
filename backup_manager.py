import os
import json
import schedule
import time
import threading
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv
import logging

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
BACKUP_DIR = "backup"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ensure backup directory exists
os.makedirs(BACKUP_DIR, exist_ok=True)

mongo_client = MongoClient(MONGO_URI)
db = mongo_client["SessionBotDB"]

def get_all_data():
    """Fetches all collections from MongoDB."""
    data = {}
    for collection_name in db.list_collection_names():
        collection = db[collection_name]
        data[collection_name] = list(collection.find())
    return data

def create_backup_file():
    """Creates a JSON backup of the entire database."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{BACKUP_DIR}/session_dump_{timestamp}.json"
    
    try:
        data = get_all_data()
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, default=str)
        logger.info(f"Backup created: {filename}")
        return filename
    except Exception as e:
        logger.error(f"Backup creation failed: {e}")
        raise

def restore_from_file(filepath):
    """Restores database from a JSON backup file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError("Backup file not found.")
        
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Clear existing collections
    for collection_name in db.list_collection_names():
        db[collection_name].drop()
        
    # Insert data back
    for collection_name, documents in data.items():
        if documents:
            db[collection_name].insert_many(documents)
            
    logger.info(f"Database restored from {filepath}")

def auto_backup_job():
    """Job to run daily at 11 PM."""
    logger.info("Running Automatic Daily Backup...")
    try:
        create_backup_file()
        logger.info("Automatic Backup Completed Successfully.")
        # Optional: Send notification to Admin Discord/Telegram here
    except Exception as e:
        logger.error(f"Automatic Backup Failed: {e}")

def initialize_scheduler():
    """Starts the scheduler for daily backups at 23:00 UTC."""
    schedule.every().day.at("23:00").do(auto_backup_job)
    logger.info("Auto Backup Scheduler started (Daily at 11 PM UTC).")
    
    # Run once immediately on startup to ensure fresh backup
    auto_backup_job()
    
    # Keep the thread alive
    while True:
        schedule.run_pending()
        time.sleep(60)

def get_auto_backup_status():
    last_run = schedule.jobs[0].next_run if schedule.jobs else "Never"
    return f"Last Auto Backup: {last_run}"

# Expose functions for main.py
create_backup_file.__module__ = __name__
initialize_scheduler.__module__ = __name__
get_auto_backup_status.__module__ = __name__
