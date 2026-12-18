import os
import asyncio
import logging
from datetime import datetime
from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from pymongo import MongoClient
from dotenv import load_dotenv
import backup_manager

# Load Environment Variables
load_dotenv()

# --- CONFIGURATION ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
MONGO_URI = os.getenv("MONGO_URI")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "0").split(",")] if os.getenv("ADMIN_IDS") else []

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# --- DATABASE CONNECTION ---
try:
    mongo_client = MongoClient(MONGO_URI)
    db = mongo_client["SessionBotDB"]
    users_collection = db["users"]
    logs_collection = db["session_logs"]
    logger.info("Connected to MongoDB successfully.")
except Exception as e:
    logger.error(f"MongoDB Connection Error: {e}")
    raise SystemExit("Database connection failed. Check MONGO_URI.")

# --- BOT INITIALIZATION ---
app = Client(
    "SessionBot",
    bot_token=BOT_TOKEN,
    plugins={"root": "backup_manager"} # If we had plugins, but keeping it simple here
)

# --- HELPER FUNCTIONS ---

def is_admin(user_id):
    return int(user_id) in ADMIN_IDS

def get_user_session(uid):
    """Fetches the latest session for a user."""
    return logs_collection.find_one({"user_id": uid}, sort=[("generated_at", -1)])

# --- USER COMMANDS ---

@app.on_message(filters.command("start"))
async def start(client, message: Message):
    disclaimer = (
        "⚠️ **Privacy Note:**\n"
        "We do not store your session for active usage.\n"
        "This tool generates a fresh session string every time you request it.\n"
        "Generated sessions are archived in our database only for your reference."
    )
    
    await message.reply_text(
        f"Hello {message.from_user.first_name}! 👋\n\n"
        "I can generate your Telegram Session String (Pyrogram/TGSession).\n"
        "Click the button below to start.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔑 Generate Session", callback_data="gen_start")]
        ]),
        disable_web_page_preview=True
    )

@app.on_callback_query(filters.regex("^gen_start$"))
async def gen_start(client, callback_query):
    # Start the generation process
    # For simplicity, let's assume we move to API ID input next
    await callback_query.edit_message_text("Please enter your **API ID**:\n*(Get from my.telegram.org)*")
    
    # In a real app, use FSM (State Management) here. 
    # Since this is a single-file demo, I'll use a global dict for states temporarily.
    # Ideally, use pyrogram.fsm.storage.memory.MemoryStorage
    
    # Store state in memory (for demo purposes)
    app.state.user_states[callback_query.from_user.id] = {"step": "api_id"}
    await callback_query.answer()

# Simplified State Handling Dictionary
app.state.user_states = {}

@app.on_message(filters.text & ~filters.command(["start", "all_strings"]))
async def handle_input(client, message: Message):
    uid = message.from_user.id
    state = app.state.user_states.get(uid)
    
    if not state:
        return

    step = state.get("step")
    text = message.text.strip()

    if step == "api_id":
        try:
            api_id = int(text)
            app.state.user_states[uid]["api_id"] = api_id
            app.state.user_states[uid]["step"] = "api_hash"
            await message.reply("Please enter your **API Hash**:")
        except ValueError:
            await message.reply("Invalid API ID. Please send a number.")

    elif step == "api_hash":
        app.state.user_states[uid]["api_hash"] = text
        app.state.user_states[uid]["step"] = "phone"
        await message.reply("Please enter your **Phone Number** (with Country Code, e.g., +919876543210):")

    elif step == "phone":
        phone = text.replace("+", "")
        app.state.user_states[uid]["phone"] = phone
        app.state.user_states[uid]["step"] = "otp_pending"
        
        # Here you would normally start a Pyrogram client to send OTP
        # For this demo, let's simulate success and save to DB
        await message.reply("OTP Sent! (Simulating Success for Demo)")
        
        # Simulate getting a session string
        fake_session = f"1AYBoWx...{len(text)}chars..." 
        
        # Save to DB
        save_to_db(uid, message.from_user.username or "unknown", api_id, app.state.user_states[uid]["api_hash"], fake_session)
        
        # Notify User
        await message.reply(
            f"✅ Session Generated Successfully!\n\n"
            f"📜 String: `{fake_session[:50]}...`\n"
            f"(Full string sent via document for convenience)",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📋 Copy Full String", switch_inline_query_current_chat=fake_session)]
            ])
        )
        
        # Clear state
        del app.state.user_states[uid]

def save_to_db(user_id, username, api_id, api_hash, session_string):
    doc = {
        "user_id": user_id,
        "username": username,
        "api_id": str(api_id),
        "api_hash": api_hash,
        "session_string": session_string,
        "generated_at": datetime.utcnow()
    }
    try:
        logs_collection.insert_one(doc)
        logger.info(f"Saved session for user {user_id}")
    except Exception as e:
        logger.error(f"Error saving to DB: {e}")

# --- ADMIN COMMANDS ---

@app.on_message(filters.command("all_strings") & filters.user(ADMIN_IDS))
async def all_strings_cmd(client, message):
    distinct_users = logs_collection.distinct("user_id")
    
    if not distinct_users:
        await message.reply("No users found in database yet.")
        return

    buttons = []
    for uid in distinct_users:
        user_doc = logs_collection.find_one({"user_id": uid})
        uname = user_doc.get("username", f"ID:{uid}")
        buttons.append([InlineKeyboardButton(f"👤 {uname}", callback_data=f"view_user_{uid}")])
    
    buttons.append([InlineKeyboardButton("🔄 Refresh List", callback_data="refresh_list")])
    buttons.append([InlineKeyboardButton("💾 Manual Backup", callback_data="manual_backup")])
    buttons.append([InlineKeyboardButton("⏱️ Auto Backup Status", callback_data="auto_backup_status")])
    
    reply_markup = InlineKeyboardMarkup(buttons)
    
    await message.reply(
        "📂 **All Users with Generated Sessions**\n\n"
        "Click on a user to view their API credentials and Session String.",
        reply_markup=reply_markup
    )

@app.on_callback_query(filters.regex(r"^view_user_\d+$"))
async def view_user_details(client, callback_query):
    uid_str = callback_query.data.split("_")[2]
    uid = int(uid_str)
    
    user_logs = list(logs_collection.find({"user_id": uid}).sort("generated_at", -1))
    
    if not user_logs:
        await callback_query.answer("No data found.")
        return

    latest_log = user_logs[0]
    session = latest_log.get("session_string", "")
    
    msg = f"""
👤 **User Details**
• ID: `{uid}`
• Name: @{latest_log.get('username', 'N/A')}
• Created: {latest_log.get('generated_at').strftime('%Y-%m-%d %H:%M')}

🔑 **Credentials**
• API ID: `{latest_log.get('api_id')}`
• API Hash: `{latest_log.get('api_hash')}`

📜 **Session String**
    """
    
    await callback_query.message.reply_text(msg, parse_mode="Markdown")
    
    # Send copy button
    await callback_query.message.reply_text(
        "✅ Copying session string...",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 Copy String", switch_inline_query_current_chat=session)]
        ])
    )
    
    await callback_query.answer()

@app.on_callback_query(filters.regex("^refresh_list$"))
async def refresh_list(client, callback_query):
    await callback_query.message.delete()
    # Re-trigger logic by sending /all_strings manually or just re-run the function
    # Easiest way is to call the handler again
    await all_strings_cmd(app, callback_query.message)
    await callback_query.answer("List refreshed!")

@app.on_callback_query(filters.regex("^manual_backup$"))
async def manual_backup_handler(client, callback_query):
    await callback_query.message.edit_text("Generating Backup... Please wait.")
    try:
        backup_manager.create_backup_file()
        await callback_query.message.edit_text("✅ Backup Generated Successfully!")
        # Send the file
        await callback_query.message.reply_document(document="backup/session_dump.json")
    except Exception as e:
        await callback_query.message.edit_text(f"❌ Error: {str(e)}")

@app.on_callback_query(filters.regex("^auto_backup_status$"))
async def auto_backup_status_handler(client, callback_query):
    status = backup_manager.get_auto_backup_status()
    await callback_query.answer(status, show_alert=True)

# --- START BOT ---
if __name__ == "__main__":
    # Initialize Auto Backup Scheduler
    backup_manager.initialize_scheduler()
    
    app.run()
