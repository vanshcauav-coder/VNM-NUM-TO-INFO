import os
import json
import html
import logging
import asyncio
from io import BytesIO
from datetime import datetime

from flask import Flask
import requests
from PIL import Image, ImageDraw, ImageFont

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ============================================================
# CONFIGURATION
# ============================================================
BOT_TOKEN = "8652995685:AAE4b0RtpMeoT1IntD0-TrC3jU47PCz8e1U"
API_URL = "https://api.vectorxo.online/lookup"
API_KEY = "vectorxo"
OWNER_ID = 8530173618
OWNER_USERNAME = "@venomx_here"
DEVELOPER = "@venomx_here"
PORT = int(os.environ.get("PORT", 10000))

# Authorized users set (persistent via a JSON file)
AUTH_FILE = "authorized_users.json"
UNAUTH_LOG_FILE = "unauth_log.json"

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Flask app for health check
flask_app = Flask(__name__)


# ============================================================
# FILE-BASED STORAGE
# ============================================================
def load_json(filepath, default):
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def save_json(filepath, data):
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

def get_authorized_users():
    return load_json(AUTH_FILE, [])

def save_authorized_users(users):
    save_json(AUTH_FILE, users)

def get_unauth_log():
    return load_json(UNAUTH_LOG_FILE, [])

def save_unauth_log(log):
    save_json(UNAUTH_LOG_FILE, log)


# ============================================================
# WELCOME IMAGE GENERATION (For Authorized Users)
# ============================================================
def create_welcome_image_auth(name, user_id, username):
    """Welcome image for AUTHORIZED users"""
    width, height = 800, 450
    img = Image.new("RGB", (width, height), (10, 20, 40))
    draw = ImageDraw.Draw(img)

    # Gradient effect
    for i in range(height):
        r = int(10 + (i / height) * 30)
        g = int(20 + (i / height) * 60)
        b = int(40 + (i / height) * 100)
        draw.line([(0, i), (width, i)], fill=(r, g, b))

    # Border
    draw.rectangle([(0, 0), (width, 5)], fill=(0, 180, 255))
    draw.rectangle([(0, height - 5), (width, height)], fill=(0, 180, 255))

    # Fonts
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_info = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except:
        font_title = ImageFont.load_default()
        font_info = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Title
    title = "🔍 NUMBER INFO BOT"
    title_bbox = draw.textbbox((0, 0), title, font=font_title)
    title_w = title_bbox[2] - title_bbox[0]
    draw.text(((width - title_w) / 2, 30), title, fill=(0, 200, 255), font=font_title)

    # Separator
    draw.line([(width // 2 - 100, 80), (width // 2 + 100, 80)], fill=(0, 180, 255), width=2)

    # User Info
    draw.text((50, 110), "👤 USER DETAILS", fill=(100, 200, 255), font=font_info)
    draw.text((50, 150), f"Name: {name}", fill=(255, 255, 255), font=font_small)
    draw.text((50, 185), f"User ID: {user_id}", fill=(200, 200, 200), font=font_small)
    if username:
        draw.text((50, 220), f"Username: @{username}", fill=(200, 200, 200), font=font_small)

    # Warning Message
    warning = "⚠️ DON'T MISUSE — YOU ARE DIRECTLY BANNED ⚠️"
    warn_bbox = draw.textbbox((0, 0), warning, font=font_info)
    warn_w = warn_bbox[2] - warn_bbox[0]
    draw.text(((width - warn_w) / 2, height - 100), warning, fill=(255, 80, 80), font=font_info)

    # Powered by
    powered = f"⚡ Powered by {DEVELOPER}"
    power_bbox = draw.textbbox((0, 0), powered, font=font_small)
    power_w = power_bbox[2] - power_bbox[0]
    draw.text(((width - power_w) / 2, height - 50), powered, fill=(0, 180, 255), font=font_small)

    img_bytes = BytesIO()
    img.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    return img_bytes


# ============================================================
# ACCESS DENIED IMAGE (For Unauthorized Users)
# ============================================================
def create_access_denied_image(name, user_id, username):
    """Access denied image for UNAUTHORIZED users"""
    width, height = 800, 450
    img = Image.new("RGB", (width, height), (30, 10, 20))
    draw = ImageDraw.Draw(img)

    # Dark red gradient (threatening look)
    for i in range(height):
        r = int(80 + (i / height) * 40)
        g = int(10 + (i / height) * 15)
        b = int(20 + (i / height) * 25)
        draw.line([(0, i), (width, i)], fill=(r, g, b))

    # Red border
    draw.rectangle([(0, 0), (width, 5)], fill=(255, 50, 50))
    draw.rectangle([(0, height - 5), (width, height)], fill=(255, 50, 50))

    # Fonts
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        font_info = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except:
        font_title = ImageFont.load_default()
        font_info = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Access Denied Title
    title = "🚫 ACCESS DENIED 🚫"
    title_bbox = draw.textbbox((0, 0), title, font=font_title)
    title_w = title_bbox[2] - title_bbox[0]
    draw.text(((width - title_w) / 2, 30), title, fill=(255, 80, 80), font=font_title)

    # User Info
    draw.text((50, 110), "⚠️ UNAUTHORIZED ACCESS ATTEMPT", fill=(255, 150, 150), font=font_info)
    draw.text((50, 160), f"Name: {name}", fill=(255, 255, 255), font=font_small)
    draw.text((50, 195), f"User ID: {user_id}", fill=(255, 200, 200), font=font_small)
    if username:
        draw.text((50, 230), f"Username: @{username}", fill=(255, 200, 200), font=font_small)

    # Warning
    warning = "⚠️ DON'T MISUSE — YOU ARE DIRECTLY BANNED ⚠️"
    warn_bbox = draw.textbbox((0, 0), warning, font=font_info)
    warn_w = warn_bbox[2] - warn_bbox[0]
    draw.text(((width - warn_w) / 2, height - 130), warning, fill=(255, 80, 80), font=font_info)

    # Contact Owner
    contact = f"📞 Please contact owner: {OWNER_USERNAME}"
    contact_bbox = draw.textbbox((0, 0), contact, font=font_info)
    contact_w = contact_bbox[2] - contact_bbox[0]
    draw.text(((width - contact_w) / 2, height - 85), contact, fill=(255, 200, 100), font=font_info)

    # User ID again at bottom
    uid_text = f"Your ID: {user_id} | Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    uid_bbox = draw.textbbox((0, 0), uid_text, font=font_small)
    uid_w = uid_bbox[2] - uid_bbox[0]
    draw.text(((width - uid_w) / 2, height - 45), uid_text, fill=(150, 150, 150), font=font_small)

    img_bytes = BytesIO()
    img.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    return img_bytes


# ============================================================
# API CALL
# ============================================================
def lookup_number(mobile):
    try:
        resp = requests.get(API_URL, params={"key": API_KEY, "mobile": mobile}, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and len(data) > 0:
                return data
            return None
        return None
    except Exception as e:
        logger.error(f"API error: {e}")
        return None


# ============================================================
# FORMAT OUTPUT
# ============================================================
def format_output(entries):
    if not entries:
        return "❌ No data found."

    output_parts = []
    total = len(entries)

    for idx, entry in enumerate(entries):
        mobile = entry.get("mobile", "N/A")
        name = entry.get("name", "N/A")
        fname = entry.get("fname", "N/A")
        address = entry.get("address", "N/A").replace("!", "\n")
        alt = entry.get("alt", "N/A")
        circle = entry.get("circle", "N/A")
        email = entry.get("email") or "N/A"
        id_no = entry.get("id") or "N/A"

        block = f"""<b>📌 ENTRY {idx+1}/{total}</b>
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>📱 Mobile:</b> <code>{mobile}</code>
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>👤 Name:</b> {html.escape(name)}
<b>👨 Father:</b> {html.escape(fname)}
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>📍 Address:</b>
<code>{html.escape(address)}</code>
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>🔄 Alt No:</b> <code>{alt}</code>
<b>📡 Circle:</b> {circle}
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>🆔 ID:</b> {id_no}
<b>📧 Email:</b> {email}
<code>━━━━━━━━━━━━━━━━━━━━━━━</code>
<b>⚡ Powered by {DEVELOPER}</b>"""

        output_parts.append(block)

    return "\n\n".join(output_parts)


# ============================================================
# BOT HANDLERS
# ============================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    first_name = user.first_name or "Unknown"
    full_name = user.full_name or first_name
    username = user.username

    authorized = get_authorized_users()
    is_owner = (user_id == OWNER_ID)

    # UNAUTHORIZED USER
    if user_id not in authorized and not is_owner:
        # Log unauthorized access
        unauth_log = get_unauth_log()
        unauth_log.append({
            "user_id": user_id,
            "username": username,
            "first_name": first_name,
            "full_name": full_name,
            "timestamp": datetime.now().isoformat()
        })
        save_unauth_log(unauth_log)

        # Notify owner
        try:
            alert_text = (
                f"🚨 <b>UNAUTHORIZED ACCESS ATTEMPT!</b>\n\n"
                f"👤 <b>Name:</b> {html.escape(full_name)}\n"
                f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
                f"📛 <b>Username:</b> @{username if username else 'None'}\n"
                f"⏰ <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                f"To approve use:\n<code>/approve {user_id}</code>"
            )
            await context.bot.send_message(chat_id=OWNER_ID, text=alert_text, parse_mode="HTML")
        except Exception as e:
            logger.error(f"Could not notify owner: {e}")

        # Send ACCESS DENIED image
        img_bytes = create_access_denied_image(full_name, user_id, username)
        await update.message.reply_photo(
            photo=img_bytes,
            caption=(
                f"🚫 <b>ACCESS DENIED</b>\n\n"
                f"Hello {html.escape(full_name)},\n"
                f"❌ You are <b>NOT AUTHORIZED</b> to use this bot.\n\n"
                f"📞 Please contact owner: <b>{OWNER_USERNAME}</b>\n\n"
                f"<code>Your ID: {user_id} has been logged.</code>"
            ),
            parse_mode="HTML"
        )
        return

    # AUTHORIZED USER
    img_bytes = create_welcome_image_auth(full_name, user_id, username)
    
    welcome_text = (
        f"✅ <b>ACCESS GRANTED</b>\n\n"
        f"👋 Welcome, {html.escape(full_name)}!\n"
        f"🆔 Your ID: <code>{user_id}</code>\n\n"
        f"📱 <b>Send any phone number</b> to get details.\n\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"⚠️ <b>DON'T MISUSE — YOU ARE DIRECTLY BANNED</b>\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"⚡ <b>Powered by {DEVELOPER}</b>"
    )

    await update.message.reply_photo(
        photo=img_bytes,
        caption=welcome_text,
        parse_mode="HTML"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    full_name = user.full_name or user.first_name or "Unknown"

    authorized = get_authorized_users()
    is_owner = (user_id == OWNER_ID)

    if user_id not in authorized and not is_owner:
        await update.message.reply_text(
            f"🚫 <b>ACCESS DENIED</b>\n\n"
            f"You are not authorized to use this bot.\n"
            f"Contact owner: {OWNER_USERNAME}\n\n"
            f"<i>Your ID: {user_id} has been logged.</i>",
            parse_mode="HTML"
        )
        return

    mobile = update.message.text.strip()
    mobile_clean = mobile.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

    if not any(c.isdigit() for c in mobile_clean):
        await update.message.reply_text(
            "❌ <b>Invalid number!</b>\n\n"
            "Please send a valid phone number.\n"
            f"Example: <code>9876543210</code> or <code>+919876543210</code>\n\n"
            f"⚡ Powered by {DEVELOPER}",
            parse_mode="HTML"
        )
        return

    status_msg = await update.message.reply_text(
        f"🔍 <b>Searching for</b> <code>{mobile_clean}</code>...\n"
        f"⏳ Please wait...",
        parse_mode="HTML"
    )

    data = lookup_number(mobile_clean)

    if not data:
        await status_msg.edit_text(
            f"❌ <b>No results found</b> for <code>{mobile_clean}</code>\n\n"
            f"• Number may not exist in database\n"
            f"• Try with country code: <code>+91{mobile_clean}</code>\n\n"
            f"⚡ Powered by {DEVELOPER}",
            parse_mode="HTML"
        )
        return

    formatted = format_output(data)
    full_header = (
        f"✅ <b>RESULTS FOUND!</b>\n"
        f"📱 <b>Number:</b> <code>{mobile_clean}</code>\n"
        f"📊 <b>Total Entries:</b> {len(data)}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    await status_msg.edit_text(full_header + formatted, parse_mode="HTML")

    # Alternate numbers fetch
    alt_numbers = set()
    for entry in data:
        alt = entry.get("alt", "")
        if alt and alt != "N/A" and alt != mobile_clean:
            alt_numbers.add(alt)

    if alt_numbers:
        for alt_num in list(alt_numbers)[:5]:
            alt_data = lookup_number(alt_num)
            if alt_data:
                alt_formatted = format_output(alt_data)
                await update.message.reply_text(alt_formatted, parse_mode="HTML")


async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text(f"🚫 Only owner {OWNER_USERNAME} can use this command.", parse_mode="HTML")
        return

    if not context.args:
        await update.message.reply_text(
            "❌ <b>Usage:</b> <code>/approve USER_ID</code>\n\n"
            "Example: <code>/approve 123456789</code>",
            parse_mode="HTML"
        )
        return

    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid User ID.", parse_mode="HTML")
        return

    authorized = get_authorized_users()
    if target_id in authorized:
        await update.message.reply_text(f"ℹ️ User <code>{target_id}</code> is already approved.", parse_mode="HTML")
        return

    authorized.append(target_id)
    save_authorized_users(authorized)

    try:
        await context.bot.send_message(
            chat_id=target_id,
            text=(
                f"✅ <b>You have been APPROVED!</b>\n\n"
                f"🎉 You can now use the Number Info Bot.\n"
                f"📱 Send any phone number to get details.\n\n"
                f"⚠️ <b>DON'T MISUSE — YOU WILL BE DIRECTLY BANNED</b>\n\n"
                f"⚡ Powered by {DEVELOPER}"
            ),
            parse_mode="HTML"
        )
    except Exception:
        pass

    await update.message.reply_text(
        f"✅ <b>User Approved!</b>\n\n"
        f"🆔 User ID: <code>{target_id}</code>\n"
        f"👥 Total Authorized: {len(authorized)}\n\n"
        f"User has been notified.",
        parse_mode="HTML"
    )


async def revoke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text(f"🚫 Only owner {OWNER_USERNAME} can use this command.", parse_mode="HTML")
        return

    if not context.args:
        await update.message.reply_text("❌ Usage: /revoke USER_ID", parse_mode="HTML")
        return

    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid User ID.", parse_mode="HTML")
        return

    authorized = get_authorized_users()
    if target_id not in authorized:
        await update.message.reply_text(f"ℹ️ User <code>{target_id}</code> is not in the authorized list.", parse_mode="HTML")
        return

    authorized.remove(target_id)
    save_authorized_users(authorized)

    await update.message.reply_text(
        f"✅ User <code>{target_id}</code> has been revoked.\n"
        f"👥 Total authorized: {len(authorized)}",
        parse_mode="HTML"
    )


async def users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text(f"🚫 Only owner {OWNER_USERNAME} can use this command.", parse_mode="HTML")
        return

    authorized = get_authorized_users()
    
    if not authorized:
        await update.message.reply_text(f"📋 No authorized users yet.\nUse <code>/approve USER_ID</code> to add users.", parse_mode="HTML")
        return

    user_list = "\n".join([f"• <code>{uid}</code>" for uid in authorized])
    await update.message.reply_text(f"👥 <b>Authorized Users ({len(authorized)})</b>\n\n{user_list}", parse_mode="HTML")


# ============================================================
# FLASK HEALTH CHECK
# ============================================================
@flask_app.route("/")
def home():
    return "✅ NUMBER INFO BOT IS RUNNING!"


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    import threading
    
    def run_flask():
        flask_app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)
    
    threading.Thread(target=run_flask, daemon=True).start()
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("approve", approve))
    application.add_handler(CommandHandler("revoke", revoke))
    application.add_handler(CommandHandler("users", users_list))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🚀 NUMBER INFO BOT STARTED!")
    print(f"👑 Owner: {OWNER_USERNAME}")
    print(f"🆔 Owner ID: {OWNER_ID}")
    
    application.run_polling()