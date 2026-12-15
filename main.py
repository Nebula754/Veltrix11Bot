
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

TOKEN = os.environ["9257040855:AAGcLaYo_FhYxdehaLH56dWHCFSRsLnwHH8"]
PORT = int(os.environ.get("PORT", "10000"))
HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")

DOMAINS = (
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
                for domain in DOMAINS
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
    }

    with yt_dlp.YoutubeDL(options) as downloader:
        downloader.download([url])

    files = [
        p for p in Path(folder).iterdir()
        if p.is_file()
    ]

    if not files:
        raise RuntimeError("Video not found")

    video = max(files, key=lambda p: p.stat().st_size)

    if video.stat().st_size > 49 * 1024 * 1024:
        raise RuntimeError("Video is too large")

    return video


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Veltrix!\n\n"
        "Send a supported video link to get started."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("Invalid or unsupported link.")
        return

    status = await update.message.reply_text("Processing your link...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            video = await asyncio.to_thread(
                download_video, url, folder
            )

            with video.open("rb") as file:
                await update.message.reply_video(
                    video=file,
                    caption="Veltrix Downloader"
                )

        await status.delete()

    except Exception:
        await status.edit_text(
            "Unable to process this video. "
            "It may be private, restricted, too large, "
            "or unavailable."
        )


def main():
    if not HOST:
        raise RuntimeError("RENDER_EXTERNAL_HOSTNAME is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_link
        )
    )

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path="telegram-webhook",
        webhook_url=f"https://{HOST}/telegram-webhook",
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
