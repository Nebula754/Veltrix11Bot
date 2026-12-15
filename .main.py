
import os
import asyncio
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("9257040855:AAGcLaYo_FhYxdehaLH56dWHCFSRsLnwHH8")

ALLOWED_DOMAINS = (
    "youtube.com", "youtu.be",
    "tiktok.com",
    "instagram.com",
    "pinterest.com", "pin.it",
)

def valid_url(url):
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        return (
            parsed.scheme == "https"
            and any(
                host == domain or host.endswith("." + domain)
                for domain in ALLOWED_DOMAINS
            )
        )
    except Exception:
        return False


def download_video(url, folder):
    options = {
        "format": "best[ext=mp4]/best",
        "outtmpl": str(Path(folder) / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "max_filesize": 49 * 1024 * 1024,
    }

    with yt_dlp.YoutubeDL(options) as downloader:
        downloader.download([url])

    files = [
        p for p in Path(folder).iterdir()
        if p.is_file()
    ]

    if not files:
        raise Exception("No video found")

    return max(files, key=lambda p: p.stat().st_size)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Veltrix!\n\n"
        "Send a supported video link to get started."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("Unsupported or invalid link.")
        return

    status = await update.message.reply_text("Downloading...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            video = await asyncio.to_thread(
                download_video, url, folder
            )

            if video.stat().st_size > 49 * 1024 * 1024:
                await status.edit_text(
                    "Video exceeds Telegram's upload limit."
                )
                return

            with video.open("rb") as file:
                await update.message.reply_video(
                    video=file,
                    caption="Downloaded by Veltrix"
                )

        await status.delete()

    except Exception:
        await status.edit_text(
            "Download failed. The link may be private, "
            "unsupported, restricted, or unavailable."
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link)
    )

    app.run_polling()


if __name__ == "__main__":
    main()
