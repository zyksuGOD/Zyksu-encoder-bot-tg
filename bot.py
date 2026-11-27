import os
import asyncio
import base64
import zlib
import gzip
import bz2
import lzma
import marshal
import subprocess
import tempfile
import shutil
from threading import Thread
from flask import Flask

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.request import HTTPXRequest

# --- CONFIGURATION ---
TOKEN = "9222711078:AAFlrsq5jat640QHUo_TTZKbUCw8U6wv43M"
DEVELOPER = "@zyksu"
CHANNEL = "@zyksufirst"

EMOJI = [chr(0x1F300 + i) for i in range(256)]
STORE = {} 

# --- FLASK KEEP ALIVE (For UptimeRobot) ---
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

# --- ENCODING LOGIC ---
def enc(fmt, raw, filename):
    if fmt == "b64":   return base64.b64encode(raw), ".b64"
    if fmt == "b32":   return base64.b32encode(raw), ".b32"
    if fmt == "b85":   return base64.b85encode(raw), ".b85"
    if fmt == "hex":   return raw.hex().encode(), ".hex"
    if fmt == "zlib":  return zlib.compress(raw), ".zlib"
    if fmt == "gzip":  return gzip.compress(raw), ".gz"
    if fmt == "bz2":   return bz2.compress(raw), ".bz2"
    if fmt == "lzma":  return lzma.compress(raw), ".lzma"
    if fmt == "number_enc": return "".join(f"{b:03d}" for b in raw).encode(), ".num"
    if fmt == "emoji_enc":  return "".join(EMOJI[b] for b in raw).encode("utf-8"), ".emoji"
    
    if fmt == "marshal":
        try:
            code = marshal.dumps(compile(raw, filename or "src", "exec"))
            return base64.b64encode(code), ".marshal"
        except Exception as e:
            raise ValueError(f"Marshal Fail: {e}")
            
    if fmt == "cython":
        tmpdir = tempfile.mkdtemp()
        src_path = os.path.join(tmpdir, "target.py")
        with open(src_path, "wb") as f:
            f.write(raw)
        try:
            subprocess.run(["cythonize", "-i", src_path], check=True, capture_output=True)
            so_files = [f for f in os.listdir(tmpdir) if f.endswith(".so")]
            if so_files:
                with open(os.path.join(tmpdir, so_files[0]), "rb") as sf:
                    return base64.b64encode(sf.read()), ".cython.b64"
            return b"Cython failed", ".err"
        except Exception as e:
            return f"Cython fail: {e}".encode(), ".err"
        finally:
            shutil.rmtree(tmpdir)
            
    return None, None

# --- ANIMATION HELPER ---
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
    msg = (
        f"⚡️ <b>THIS BOT MADE ZYKSU</b> ⚡️\n\n"
        f"<b>DEVELOPER</b> - {DEVELOPER}\n"
        f"<b>CHANNEL</b> - {CHANNEL}"
    )
    
    kb = [
        [InlineKeyboardButton("START ENCODING", callback_data="start_encoding")],
        [InlineKeyboardButton("DEVELOPER & CHANNEL", url=f"https://t.me/{CHANNEL.replace('@','')}")]
    ]
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def start_encoding_btn(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("➤ <b>SEND YOUR FILE</b>", parse_mode="HTML")

async def got_file(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    f = await doc.get_file()
    raw = await f.download_as_bytearray()
    STORE[update.effective_user.id] = (bytes(raw), doc.file_name)
    
    kb = [
        [InlineKeyboardButton("BASE64", callback_data="enc:b64"),
         InlineKeyboardButton("BASE32", callback_data="enc:b32"),
         InlineKeyboardButton("BASE85", callback_data="enc:b85"),
         InlineKeyboardButton("HEX", callback_data="enc:hex")],
         
        [InlineKeyboardButton("ZLIB", callback_data="enc:zlib"),
         InlineKeyboardButton("GZIP", callback_data="enc:gzip"),
         InlineKeyboardButton("BZ2", callback_data="enc:bz2"),
         InlineKeyboardButton("LZMA", callback_data="enc:lzma")],
         
        [InlineKeyboardButton("NUMBER ENC", callback_data="enc:number_enc"),
         InlineKeyboardButton("EMOJI ENC", callback_data="enc:emoji_enc"),
         InlineKeyboardButton("MARSHAL", callback_data="enc:marshal"),
         InlineKeyboardButton("CYTHON", callback_data="enc:cython")]
    ]
    await update.message.reply_text("<b>CHOOSE ENCODING FORMAT:</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    fmt = q.data.split(":")[1]
    
    if uid not in STORE:
        await q.edit_message_text("⚠️ <b>FILE EXPIRED. SEND AGAIN.</b>", parse_mode="HTML")
        return
        
    raw, name = STORE[uid]
    
    await animate_loading(q.message, "FILE ENCODING START. PLEASE WAIT...")
    
    try:
        out, ext = enc(fmt, raw, name)
        if not out:
            await q.edit_message_text("⚠️ <b>FORMAT ERROR.</b>", parse_mode="HTML")
            return
            
        path = f"/tmp/{uid}_{fmt}{ext}"
        with open(path, "wb") as f:
            f.write(out)
            
        await q.message.reply_document(open(path, "rb"), filename=f"{name}{ext}")
        os.unlink(path)
        
        caption = (
            f"✅ <b>ENCODING COMPLETED</b>\n\n"
            f"➤ <b>ENCODE:</b> {fmt.upper()}\n"
            f"➤ <b>DEVELOPER:</b> {DEVELOPER}\n"
            f"➤ <b>CHANNEL:</b> {CHANNEL}\n\n"
            f"<i>/start for another encoding</i>"
        )
        await q.edit_message_text(caption, parse_mode="HTML")
        
    except Exception as e:
        await q.edit_message_text(f"❌ <b>FAIL:</b> {e}", parse_mode="HTML")

def main():
    keep_alive() 
    
    req = HTTPXRequest(connection_pool_size=8)
    app_bot = Application.builder().token(TOKEN).request(req).build()
    
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CallbackQueryHandler(start_encoding_btn, pattern="^start_encoding$"))
    app_bot.add_handler(MessageHandler(filters.Document.ALL, got_file))
    app_bot.add_handler(CallbackQueryHandler(on_button, pattern="^enc:"))
    
    print("Bot is running...")
    app_bot.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()