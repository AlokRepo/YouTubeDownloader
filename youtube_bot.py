import os
import telebot
from telebot import types
import yt_dlp as youtube_dl

# --- Environment variable for BOT_TOKEN ---
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise ValueError("Error: BOT_TOKEN environment variable not set.")

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# --- Helper function ---
def download_video(url, format_choice=None, is_youtube=False):
    ydl_opts = {"outtmpl": "download.%(ext)s", "noplaylist": True}

    if is_youtube:
        if format_choice == "audio":
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}]
        elif format_choice == "360p":
            ydl_opts["format"] = "best[height<=360]"
        elif format_choice == "720p":
            ydl_opts["format"] = "best[height<=720]"
        else:
            ydl_opts["format"] = "bestvideo+bestaudio/best"
    else:
        ydl_opts["format"] = "best"

    with youtube_dl.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

    # Adjust filename for MP3
    if is_youtube and format_choice == "audio":
        filename = os.path.splitext(filename)[0] + ".mp3"

    return filename

# --- Handlers ---
@bot.message_handler(commands=["start", "help"])
def send_welcome(message):
    bot.reply_to(message, "👋 Send me a YouTube, Instagram, Pinterest, or TikTok link to download.\n\nYouTube supports format selection.")

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    url = message.text.strip()
    chat_id = message.chat.id

    if "youtube.com" in url or "youtu.be" in url:
        # Show inline buttons for YouTube
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🎵 Audio (MP3)", callback_data=f"yt|audio|{url}"))
        markup.add(types.InlineKeyboardButton("📹 360p", callback_data=f"yt|360p|{url}"))
        markup.add(types.InlineKeyboardButton("📹 720p", callback_data=f"yt|720p|{url}"))
        bot.send_message(chat_id, "Choose a YouTube format:", reply_markup=markup)
    else:
        # For other platforms, just show coming soon
        bot.send_message(chat_id, "🚧 This feature is coming soon! Only YouTube is supported for now.")

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    try:
        platform, choice, url = call.data.split("|", 2)
        chat_id = call.message.chat.id

        # Remove buttons for cleaner UI
        bot.edit_message_text(f"⏳ Downloading {choice} from YouTube...", chat_id, call.message.message_id)

        filename = download_video(url, format_choice=choice, is_youtube=True)
        with open(filename, "rb") as f:
            bot.send_document(chat_id, f)

        # Clean up
        os.remove(filename)
        bot.edit_message_text(f"✅ Download complete: {choice}", chat_id, call.message.message_id)

    except Exception as e:
        bot.send_message(call.message.chat.id, f"❌ Error: {e}")

# --- Start the bot ---
print("🤖 Bot is running...")
bot.infinity_polling()
