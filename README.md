# Zyksu Premium Encoder Bot

A powerful Telegram bot for encoding and decoding files with multiple formats, styled with a bold and classic interface.

## Features

- **Encode Formats:** Base64, Base32, Base85, Hex, Zlib, Gzip, Bz2, Lzma, Number Enc, Emoji Enc, Marshal.
- **Decode Support:** All the above formats can be decoded back to their original `.py` state.
- **Cross-Bot Logging:** Sends encoded/decoded file details directly to the admin's log bot.
- **Admin Panel:** Live stats on users, total encodes, top encoders, and a broadcast messaging tool (`/send_text`).
- **Keep Alive:** Integrated Flask server for UptimeRobot pings to prevent Render sleep.
- **Watermarking:** Automatically adds a branded hashtag header to every encoded file.
- **Mobile Ready:** Works seamlessly on Pydroid 3 and other terminals after decoding.

## Commands

### User Commands
- `/start` - Initialize the bot and open the main menu.

### Admin Commands (Restricted)
- `/total_users` - Shows the total number of users who started the bot.
- `/total_enc` - Shows the total number of files encoded.
- `/status` - Shows both total users and total encodes.
- `/most_enc` - Displays the top 5 users with the most encodes.
- `/send_text` - Broadcasts a message or forwarded post to all bot users.

## Deployment (Render)

1. Fork this repository.
2. Go to [Render](https://render.com) and create a new **Web Service**.
3. Connect your GitHub repository.
4. Set the following:
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
5. Add an Environment Variable:
   - `PORT` = `8080`
6. Deploy.

## UptimeRobot Setup
To prevent Render from sleeping (free tier), monitor your Render URL on [UptimeRobot](https://uptimerobot.com) with a 5-minute HTTP(s) interval.

---
**Developer:** @zyksu  
**Channel:** @zyksufirst  
**Portal:** @zyksuportal