import os
import json
import asyncio
import base64
import zlib
import gzip
import bz2
import lzma
import marshal
from threading import Thread
from flask import Flask

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.request import HTTPXRequest

# --- CONFIGURATION ---
TOKEN = "9222711078:AAFlrsq5jat640QHUo_TTZKbUCw8U6wv43M"
LOG_BOT_TOKEN = "9093552718:AAGgg9jVbMnAwltzIcX2T80mCTLBtwd-W_A"
ADMIN_ID = 8704613141
DEVELOPER = "@zyksu"
CHANNEL = "@zyksufirst"
PORTAL = "@zyksuportal"
BOT_LINK = "@Zyksu_encoder_bot"

EMOJI = [chr(0x1F300 + i) for i in range(256)]
STORE = {} 
DB_FILE = "db.json"

HEADER = f"#THIS ENCODE FILE ENCODED BY ZYKSU PREMIUM ENCODER BOT {BOT_LINK} // DEVELOPER - {DEVELOPER} // CHANNEL - {CHANNEL} // PORTAL - {PORTAL}\n"

# --- DATABASE LOGIC ---
def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"users": [], "encodes": 0, "user_counts": {}}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

# --- CROSS BOT LOGGER ---
async def log_to_other_bot(user_id, action, filename):
    try:
        log_app = Application.builder().token(LOG_BOT_TOKEN).build()
        msg = f"📥 **NEW {action}**\n\n👤 User ID: `{user_id}`\n📄 File: `{filename}`"
        await log_app.bot.send_message(chat_id=ADMIN_ID, text=msg, parse_mode="Markdown")
    except Exception:
        pass

# --- FLASK KEEP ALIVE ---
app = Flask('')
@app.route('/')
def home():
    return "BOT IS ALIVE", 200

def run_flask():
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

# --- ENCODING / DECODING LOGIC ---
def enc(fmt, raw, orig_name):
    header_bytes = HEADER.encode()
    payload = None
    ext = ""

    if fmt == "b64":   payload = base64.b64encode(raw); ext = ".b64"
    elif fmt == "b32": payload = base64.b32encode(raw); ext = ".b32"
    elif fmt == "b85": payload = base64.b85encode(raw); ext = ".b85"
    elif fmt == "hex": payload = raw.hex().encode(); ext = ".hex"
    elif fmt == "zlib":payload = zlib.compress(raw); ext = ".zlib"
    elif fmt == "gzip":payload = gzip.compress(raw); ext = ".gz"
    elif fmt == "bz2": payload = bz2.compress(raw); ext = ".bz2"
    elif fmt == "lzma":payload = lzma.compress(raw); ext = ".lzma"
    elif fmt == "number_enc": payload = "".join(f"{b:03d}" for b in raw).encode(); ext = ".num"
    elif fmt == "emoji_enc":  payload = "".join(EMOJI[b] for b in raw).encode("utf-8"); ext = ".emoji"
    elif fmt == "marshal":
        try:
            payload = base64.b64encode(marshal.dumps(compile(raw, orig_name, "exec"))); ext = ".marshal"
        except Exception as e:
            raise ValueError(f"Marshal Fail: {e}")

    if payload:
        return header_bytes + payload, ext
    return None, None

def dec(fmt, raw):
    lines = raw.split(b'\n', 1)
    if len(lines) > 1 and b"#THIS ENCODE FILE" in lines[0]:
        raw = lines[1]

    if fmt == "b64":   return base64.b64decode(raw)
    if fmt == "b32":   return base64.b32decode(raw)
    if fmt == "b85":   return base64.b85decode(raw)
    if fmt == "hex":   return bytes.fromhex(raw.decode())
    if fmt == "zlib":  return zlib.decompress(raw)
    if fmt == "gzip":  return gzip.decompress(raw)
    if fmt == "bz2":   return bz2.decompress(raw)
    if fmt == "lzma":  return lzma.decompress(raw)
    if fmt == "number_enc":
        s = raw.decode().strip().replace('\n', '')
        return bytes(int(s[i:i+3]) for i in range(0, len(s), 3))
    if fmt == "emoji_enc":
        s = raw.decode("utf-8").strip()
        return bytes(EMOJI.index(ch) for ch in s)
    if fmt == "marshal":
        return marshal.loads(base64.b64decode(raw))
    return None

# --- ANIMATION ---
async def animate_loading(message, text_base):
    frames = ["⏳", "⌛️", "⏳", "⌛️"]
    for _ in range(2):
        for frame in frames:
            try:
                await message.edit_text(f"{frame} <b>{text_base}</b>", parse_mode="HTML")
                await asyncio.sleep(0.5)
            except:
                pass 

# --- HANDLERS ---

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    uid = update.effective_user.id
    if uid not in db["users"]:
        db["users"].append(uid)
        save_db(db)

    msg = (
        f"⚡️ <b>THIS BOT MADE ZYKSU</b> ⚡️\n\n"
        f"<b>DEVELOPER</b> - {DEVELOPER}\n"
        f"<b>CHANNEL</b> - {CHANNEL}"
    )
    
    kb = [
        [InlineKeyboardButton("START ENCODING", callback_data="start_enc")],
        [InlineKeyboardButton("DEVELOPER", url=f"https://t.me/{DEVELOPER.replace('@','')}"),
         InlineKeyboardButton("CHANNEL", url=f"https://t.me/{CHANNEL.replace('@','')}")]
    ]
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def start_enc_btn(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    kb = [
        [InlineKeyboardButton("ENCODE", callback_data="mode_enc"),
         InlineKeyboardButton("DECODE", callback_data="mode_dec")]
    ]
    await q.edit_message_text("➤ <b>SELECT MODE:</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def mode_select(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    mode = q.data.split("_")[1] 
    
    kb = [[InlineKeyboardButton("SEND YOUR FILE", callback_data=f"wait_{mode}")]]
    await q.edit_message_text(f"➤ <b>MODE: {mode.upper()}</b>\n\nClick below to send file.", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def wait_file(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    mode = q.data.split("_")[1]
    
    # Save mode in user_data temporarily so the next file knows what to do
    ctx.user_data['mode'] = mode
    await q.edit_message_text(f"📥 <b>SEND YOUR FILE NOW</b> ({mode.upper()})", parse_mode="HTML")

async def got_file(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    mode = ctx.user_data.get('mode', 'enc') # Default to encode
    
    doc = update.message.document
    f = await doc.get_file()
    raw = await f.download_as_bytearray()
    STORE[update.effective_user.id] = {"raw": bytes(raw), "name": doc.file_name, "mode": mode}
    
    if mode == "enc":
        kb = [
            [InlineKeyboardButton("BASE64", callback_data="enc:b64"), InlineKeyboardButton("BASE32", callback_data="enc:b32"), InlineKeyboardButton("BASE85", callback_data="enc:b85"), InlineKeyboardButton("HEX", callback_data="enc:hex")],
            [InlineKeyboardButton("ZLIB", callback_data="enc:zlib"), InlineKeyboardButton("GZIP", callback_data="enc:gzip"), InlineKeyboardButton("BZ2", callback_data="enc:bz2"), InlineKeyboardButton("LZMA", callback_data="enc:lzma")],
            [InlineKeyboardButton("NUMBER ENC", callback_data="enc:number_enc"), InlineKeyboardButton("EMOJI ENC", callback_data="enc:emoji_enc"), InlineKeyboardButton("MARSHAL", callback_data="enc:marshal")]
        ]
    else:
        kb = [
            [InlineKeyboardButton("BASE64", callback_data="dec:b64"), InlineKeyboardButton("BASE32", callback_data="dec:b32"), InlineKeyboardButton("BASE85", callback_data="dec:b85"), InlineKeyboardButton("HEX", callback_data="dec:hex")],
            [InlineKeyboardButton("ZLIB", callback_data="dec:zlib"), InlineKeyboardButton("GZIP", callback_data="dec:gzip"), InlineKeyboardButton("BZ2", callback_data="dec:bz2"), InlineKeyboardButton("LZMA", callback_data="dec:lzma")],
            [InlineKeyboardButton("NUMBER DEC", callback_data="dec:number_enc"), InlineKeyboardButton("EMOJI DEC", callback_data="dec:emoji_enc"), InlineKeyboardButton("MARSHAL", callback_data="dec:marshal")]
        ]
    await update.message.reply_text(f"<b>CHOOSE {mode.upper()} FORMAT:</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    data = q.data.split(":")
    action = data[0] 
    fmt = data[1]
    
    if uid not in STORE:
        await q.edit_message_text("⚠️ <b>FILE EXPIRED. SEND AGAIN.</b>", parse_mode="HTML")
        return
        
    raw = STORE[uid]["raw"]
    name = STORE[uid]["name"]
    
    await animate_loading(q.message, f"{action.upper()}DING START. PLEASE WAIT...")
    
    try:
        if action == "enc":
            out, ext = enc(fmt, raw, name)
            new_name = f"{name}{ext}"
        else:
            out = dec(fmt, raw)
            base = name.split('.')[0]
            new_name = f"{base}_{fmt}_enc.py"
            if not out:
                await q.edit_message_text("⚠️ <b>DECODE ERROR. INVALID FORMAT.</b>", parse_mode="HTML")
                return
        
        path = f"/tmp/{uid}_{new_name}"
        with open(path, "wb") as f:
            f.write(out)
            
        await q.message.reply_document(open(path, "rb"), filename=new_name)
        os.unlink(path)
        
        db = load_db()
        if action == "enc":
            db["encodes"] += 1
            db["user_counts"][str(uid)] = db["user_counts"].get(str(uid), 0) + 1
            save_db(db)
            
        asyncio.create_task(log_to_other_bot(uid, action.upper(), new_name))
        
        caption = (
            f"✅ <b>{action.upper()}DING COMPLETED</b>\n\n"
            f"➤ <b>TYPE:</b> {fmt.upper()}\n"
            f"➤ <b>DEVELOPER:</b> {DEVELOPER}\n"
            f"➤ <b>CHANNEL:</b> {CHANNEL}\n\n"
            f"<i>/start for another {action}oding</i>"
        )
        await q.edit_message_text(caption, parse_mode="HTML")
        
    except Exception as e:
        await q.edit_message_text(f"❌ <b>FAIL:</b> {e}", parse_mode="HTML")

# --- ADMIN COMMANDS ---

async def admin_only(update: Update):
    return update.effective_user.id == ADMIN_ID

async def total_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await admin_only(update): return
    db = load_db()
    await update.message.reply_text(f"👥 **Total Users:** {len(db['users'])}", parse_mode="Markdown")

async def total_enc(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await admin_only(update): return
    db = load_db()
    await update.message.reply_text(f"📁 **Total Encodes:** {db['encodes']}", parse_mode="Markdown")

async def status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await admin_only(update): return
    db = load_db()
    await update.message.reply_text(f"📊 **STATUS**\n\nUsers: `{len(db['users'])}`\nEncodes: `{db['encodes']}`", parse_mode="Markdown")

async def most_enc(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await admin_only(update): return
    db = load_db()
    counts = db.get("user_counts", {})
    if not counts:
        await update.message.reply_text("No encodes yet.")
        return
    
    top = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:5]
    text = "🏆 **TOP ENCODERS**\n\n"
    for i, (uid, c) in enumerate(top):
        text += f"{i+1}. User `{uid}` - {c} files\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def send_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await admin_only(update): return
    if not update.message.reply_to_message and len(ctx.args) == 0:
        await update.message.reply_text("Reply to a message or provide text.")
        return
        
    db = load_db()
    success = 0
    msg_obj = update.message.reply_to_message if update.message.reply_to_message else update.message
    text = " ".join(ctx.args) if ctx.args else None

    for uid in db["users"]:
        try:
            if text:
                await update.bot.send_message(chat_id=uid, text=text)
            else:
                await msg_obj.copy(chat_id=uid)
            success += 1
            await asyncio.sleep(0.05) 
        except:
            pass
    await update.message.reply_text(f"✅ Sent to {success} users.")

def main():
    keep_alive() 
    req = HTTPXRequest(connection_pool_size=8)
    app_bot = Application.builder().token(TOKEN).request(req).build()
    
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CommandHandler("total_users", total_users))
    app_bot.add_handler(CommandHandler("total_enc", total_enc))
    app_bot.add_handler(CommandHandler("status", status))
    app_bot.add_handler(CommandHandler("most_enc", most_enc))
    app_bot.add_handler(CommandHandler("send_text", send_text))

    app_bot.add_handler(CallbackQueryHandler(start_enc_btn, pattern="^start_enc$"))
    app_bot.add_handler(CallbackQueryHandler(mode_select, pattern="^mode_"))
    app_bot.add_handler(CallbackQueryHandler(wait_file, pattern="^wait_"))
    app_bot.add_handler(MessageHandler(filters.Document.ALL, got_file))
    app_bot.add_handler(CallbackQueryHandler(on_button, pattern="^(enc|dec):"))
    
    print("Bot is running...")
    app_bot.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()