# Telegram Session Generator Bot

A powerful, uncensored Telegram Bot to generate Pyrogram/Telethon Session Strings.
Hosted on Render + MongoDB Atlas. Fully Free.

## ✨ Features

- **Fresh Generation:** Generates new session strings every time.
- **Persistent Archive:** Stores generated strings in DB for admin review.
- **Admin Control:** View all users, their API IDs, Hashes, and Sessions.
- **Backup & Restore:** 
  - Manual Backup via Admin Command.
  - Automatic Daily Backup at 11:00 PM UTC.
- **Force Sub Support:** (Add logic here if needed)
- **Uncensored:** No restrictions on content.

## 🛠️ Tech Stack

- **Language:** Python 3.10+
- **Library:** Pyrogram v2
- **Database:** MongoDB Atlas (Free Tier)
- **Hosting:** Render (Free Web Service)
- **Monitoring:** UptimeRobot

## 📦 Commands

### User Commands
- `/start` - Start the bot.
- `Generate Session` (Button) - Starts the generation flow.

### Admin Commands (Only for configured ADMIN_IDS)
- `/all_strings` - Lists all users who have generated a session. Click to view details.
- `/backup_manual` - Triggers an immediate backup download.
- `/restore <file>` - Restores DB from an uploaded JSON file.

## 🚀 Deployment Guide (Render + MongoDB)

### 1. Prerequisites
- A GitHub Account.
- A MongoDB Atlas Account (Free Cluster).
- A Telegram Bot Token (from @BotFather).

### 2. Setup MongoDB
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas).
2. Create a Free Cluster (M0).
3. Get the Connection String (e.g., `mongodb+srv://...`).

### 3. Setup Render
1. Push this code to a GitHub Repository.
2. Go to [Render Dashboard](https://dashboard.render.com/) and create a **New Web Service**.
3. Connect your GitHub Repo.
4. Set the following Environment Variables:
   - `BOT_TOKEN`: Your bot token.
   - `MONGO_URI`: Your MongoDB connection string.
   - `ADMIN_IDS`: Comma-separated list of your User IDs (e.g., `123456789,987654321`).
5. Deploy.

### 4. Monitoring (UptimeRobot)
Since Render Free tier sleeps after 15 mins of inactivity:
1. Go to [UptimeRobot](https://uptimerobot.com/).
2. Add a new **HTTP(s) Alert Monitor**.
3. Paste your Render URL (e.g., `https://session-bot.onrender.com`).
4. Set check interval to 5 minutes.

## 🔧 Common Errors & Fixes

| Error | Solution |
|-------|----------|
| `ModuleNotFoundError` | Ensure `requirements.txt` is present and correct. |
| `MongoConnectionError` | Check if IP whitelist in MongoDB Atlas allows `0.0.0.0/0`. |
| Bot not responding | Check UptimeRobot logs; if server is down, UptimeRobot will wake it up. |

## 📄 License
MIT License. Feel free to modify and distribute.
