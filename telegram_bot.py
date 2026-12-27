import asyncio
import logging
from contextlib import suppress
from telegram import Update, BotCommand
from telegram.constants import ChatAction
from telegram.error import TelegramError
from telegram.ext import (Application, CommandHandler, MessageHandler, ContextTypes, filters)
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from app.agent import AIAgent
from app.config import Config
from app.vision import UnreadableImageError, extract_math_from_image

# =========================
# Logging
# =========================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


# =========================
# User Access Control
# =========================

def is_authorized(update: Update) -> bool:

    if not update.effective_user:
        return False

    if not update.effective_chat:
        return False

    if update.effective_chat.type != "private":
        return False

    return (
        update.effective_user.id
        in Config.TELEGRAM_ALLOWED_USERS
    )


def get_user_id(update: Update) -> str:

    return f"telegram:{update.effective_user.id}"


# =========================
# Application Lifecycle
# =========================

async def post_init(application: Application):

    Config.MEMORY_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    memory_context = AsyncSqliteSaver.from_conn_string(
        str(Config.MEMORY_DB_PATH)
    )

    checkpointer = await memory_context.__aenter__()

    try:

        application.bot_data["agent"] = AIAgent(
            checkpointer=checkpointer
        )

        await application.bot.set_my_commands([
            BotCommand("start", "شروع MathGPT"),
            BotCommand("help", "راهنما"),
            BotCommand("clear", "پاک کردن حافظه"),
            BotCommand("id", "نمایش شناسه کاربری")
        ])

    except BaseException:

        await memory_context.__aexit__(
            None, None, None
        )

        raise

    application.bot_data["memory_context"] = (
        memory_context
    )

    logger.info("MathGPT agent initialized.")


async def post_shutdown(application: Application):

    memory_context = application.bot_data.get(
        "memory_context"
    )

    if memory_context:

        await memory_context.__aexit__(
            None, None, None
        )

    logger.info("Memory database closed.")


# =========================
# Commands
# =========================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not is_authorized(update):

        await update.message.reply_text(
            "شما مجوز استفاده از این ربات را ندارید.\n"
            "برای مشاهده شناسه خود از /id استفاده کنید."
        )

        return

    await update.message.reply_text(
        "سلام! من MathGPT هستم.\n\n"
        "سؤال ریاضی را متنی بفرستید یا عکس صورت‌مسئله را ارسال کنید.\n"
        "اول متن سؤال را از روی عکس می‌خوانم، بعد جواب را مرحله‌به‌مرحله برمی‌گردانم.\n\n"
        "/help - راهنما\n"
        "/clear - پاک کردن حافظه\n"
        "/id - شناسه کاربری"
    )


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not is_authorized(update):

        await update.message.reply_text(
            "دسترسی غیرمجاز."
        )

        return

    await update.message.reply_text(
        "قابلیت‌های MathGPT:\n\n"
        "• حل سؤال ریاضی متنی\n"
        "• دریافت عکس یا فایل تصویری سؤال\n"
        "• استخراج متن دقیق از روی عکس\n"
        "• حل مرحله‌به‌مرحله با جواب نهایی مشخص\n"
        "• به خاطر سپردن مکالمه برای اصلاح سؤال\n\n"
        "اگر متن استخراج‌شده اشتباه بود، صورت درست را دوباره بفرستید.\n\n"
        "/clear - پاک کردن تاریخچه"
    )


async def show_id(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        f"Your Telegram ID: {update.effective_user.id}"
    )


async def clear_memory(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not is_authorized(update):

        await update.message.reply_text(
            "دسترسی غیرمجاز."
        )

        return

    agent = context.application.bot_data["agent"]

    await agent.clear_history(
        get_user_id(update)
    )

    await update.message.reply_text(
        "حافظه مکالمه شما پاک شد."
    )


# =========================
# Typing Indicator
# =========================

async def keep_typing(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int
):

    while True:

        try:

            await context.bot.send_chat_action(
                chat_id=chat_id,
                action=ChatAction.TYPING
            )

        except TelegramError:

            logger.warning(
                "Could not send typing action."
            )

        await asyncio.sleep(4)


# =========================
# Long Message Handler
# =========================

def split_message(text: str, chunk_size: int = 3500) -> list[str]:

    remaining = (text or "").strip()

    if not remaining:
        return ["پاسخ متنی دریافت نشد."]

    chunks = []

    while remaining:

        if len(remaining) <= chunk_size:
            chunks.append(remaining)
            break

        split_at = remaining.rfind("\n", 0, chunk_size)

        if split_at < chunk_size // 2:
            split_at = remaining.rfind(" ", 0, chunk_size)

        if split_at < chunk_size // 2:
            split_at = chunk_size

        chunks.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].strip()

    return chunks


async def send_long_message(message, text: str):

    for chunk in split_message(text):
        await message.reply_text(chunk)


# =========================
# Shared request helpers
# =========================

async def reject_unauthorized(update: Update) -> bool:

    if is_authorized(update):
        return False

    await update.message.reply_text(
        "شما مجوز استفاده از این ربات را ندارید."
    )

    return True


async def download_image_bytes(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> bytes:

    message = update.message
    file_id = None
    file_size = None

    if message.photo:

        photo = message.photo[-1]
        file_id = photo.file_id
        file_size = photo.file_size

    elif (
        message.document
        and (message.document.mime_type or "").startswith("image/")
    ):

        file_id = message.document.file_id
        file_size = message.document.file_size

    if not file_id:

        raise UnreadableImageError(
            "No image was found in the message."
        )

    if file_size and file_size > Config.MAX_IMAGE_BYTES:

        raise UnreadableImageError(
            "The image is larger than the allowed size."
        )

    telegram_file = await context.bot.get_file(file_id)
    image_bytes = bytes(
        await telegram_file.download_as_bytearray()
    )

    if len(image_bytes) > Config.MAX_IMAGE_BYTES:

        raise UnreadableImageError(
            "The image is larger than the allowed size."
        )

    return image_bytes


async def run_with_typing(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    worker
):

    typing_task = asyncio.create_task(
        keep_typing(
            context,
            update.effective_chat.id
        )
    )

    try:
        await worker()

    finally:

        typing_task.cancel()

        with suppress(asyncio.CancelledError):
            await typing_task


# =========================
# Main AI Message Handler
# =========================

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if await reject_unauthorized(update):
        return

    user_message = update.message.text.strip()

    if not user_message:
        return

    if len(user_message) > 4000:

        await update.message.reply_text(
            "لطفاً پیام کوتاه‌تری ارسال کنید."
        )

        return

    user_id = get_user_id(update)
    agent = context.application.bot_data["agent"]

    async def worker():

        try:

            response = await agent.solve_problem(
                problem=user_message,
                user_id=user_id,
                source="text"
            )

            await send_long_message(
                update.message,
                response
            )

        except Exception:

            logger.exception(
                "Agent processing failed for user %s",
                user_id
            )

            await update.message.reply_text(
                "متأسفانه خطایی در پردازش درخواست رخ داد."
            )

    await run_with_typing(update, context, worker)


async def handle_photo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if await reject_unauthorized(update):
        return

    user_id = get_user_id(update)
    agent = context.application.bot_data["agent"]
    caption = (update.message.caption or "").strip()

    async def worker():

        try:

            await update.message.reply_text(
                "عکس دریافت شد. در حال خواندن صورت سؤال..."
            )

            image_bytes = await download_image_bytes(
                update,
                context
            )

            extracted_problem = await extract_math_from_image(
                image_bytes,
                caption=caption
            )

            await send_long_message(
                update.message,
                "صورت سؤال استخراج‌شده:\n"
                f"{extracted_problem}\n\n"
                "اگر متن بالا اشتباه است، صورت درست را متنی بفرستید.\n"
                "در حال حل سؤال..."
            )

            response = await agent.solve_problem(
                problem=extracted_problem,
                user_id=user_id,
                caption=caption,
                source="image"
            )

            await send_long_message(
                update.message,
                response
            )

        except UnreadableImageError:

            logger.info(
                "Unreadable math image from user %s",
                user_id
            )

            await update.message.reply_text(
                "نتوانستم صورت سؤال را از روی این عکس بخوانم.\n"
                "لطفاً عکس واضح‌تری بفرستید یا سؤال را متنی ارسال کنید."
            )

        except Exception:

            logger.exception(
                "Image processing failed for user %s",
                user_id
            )

            await update.message.reply_text(
                "متأسفانه خطایی در پردازش عکس رخ داد."
            )

    await run_with_typing(update, context, worker)


async def handle_unsupported(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if await reject_unauthorized(update):
        return

    await update.message.reply_text(
        "لطفاً سؤال ریاضی را به صورت متن، عکس، یا فایل تصویری بفرستید."
    )


# =========================
# Run Telegram Bot
# =========================

def main():

    if not Config.TELEGRAM_BOT_TOKEN:

        raise ValueError(
            "TELEGRAM_BOT_TOKEN is not configured."
        )

    application = (
        Application.builder()
        .token(Config.TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .concurrent_updates(False)
        .build()
    )

    private = filters.ChatType.PRIVATE

    application.add_handler(
        CommandHandler("start", start, filters=private)
    )

    application.add_handler(
        CommandHandler("help", help_command, filters=private)
    )

    application.add_handler(
        CommandHandler("id", show_id, filters=private)
    )

    application.add_handler(
        CommandHandler("clear", clear_memory, filters=private)
    )

    application.add_handler(
        MessageHandler(
            private & filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    application.add_handler(
        MessageHandler(
            private & (filters.PHOTO | filters.Document.IMAGE),
            handle_photo
        )
    )

    application.add_handler(
        MessageHandler(
            private & ~filters.COMMAND,
            handle_unsupported
        )
    )

    logger.info("MathGPT Telegram bot started.")

    application.run_polling(
        allowed_updates=["message"]
    )


if __name__ == "__main__":

    main()
