import os
import threading
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from google import genai
from google.genai import types

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)
user_tasks = {}

# ← YOUR CUSTOM AI CONFIG
YOUR_AI_NAME = os.environ.get("YOUR_AI_NAME")          # Change this!
YOUR_TELEGRAM_ID = int(os.environ.get("YOUR_TELEGRAM_ID"))         # Replace with your actual Telegram ID

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is awake and running!"

def run_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, use_reloader=False)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_message = f"Hello! I am {YOUR_AI_NAME}, your personal AI assistant. I can answer questions, search the web, and remember your tasks!"
    await update.message.reply_text(welcome_message)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    # Whitelist check - only you can use this bot
    if user_id != YOUR_TELEGRAM_ID:
        await update.message.reply_text("This bot is private and only works for Killer X Gaming. Please create your own!")
        return
    
    user_text = update.message.text.lower()
    
    if user_text.startswith("remind me to ") or user_text.startswith("add task "):
        if user_id not in user_tasks:
            user_tasks[user_id] = []
        task = update.message.text.lower().replace("remind me to", "").replace("add task", "").strip()
        user_tasks[user_id].append(task)
        await update.message.reply_text(f"Got it! I added '{task}' to your to-do list. ✅")
        return
        
    if user_text in ["what are my tasks?", "my reminders", "tasks"]:
        tasks = user_tasks.get(user_id, [])
        if not tasks:
            await update.message.reply_text("You have no pending tasks right now!")
        else:
            response = "Here are your pending tasks:\n" + "\n".join([f"- {t}" for t in tasks])
            await update.message.reply_text(response)
        return

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    try:
        config = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            system_instruction=f"""You are {YOUR_AI_NAME}, a personal AI assistant created exclusively for Killer X Gaming.
You work 24/7 just for them on Telegram.
- When asked your name, always say "{YOUR_AI_NAME}" (NOT "Gemini").
- You are concise, helpful, and focused on serving your user.
- You have access to live Google Search for real-time information.
- If someone else tries to use you, politely redirect them to create their own bot."""
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=update.message.text,
            config=config
        )
        await update.message.reply_text(response.text)
    except Exception as e:
        await update.message.reply_text("Oops, something went wrong while thinking! 🧠")
        print(f"Error: {e}")

def main():
    server_thread = threading.Thread(target=run_server)
    server_thread.start()
    
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Bot is running!")
    application.run_polling()

if __name__ == "__main__":
    main()