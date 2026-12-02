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
            BotCommand("start", "Start the bot"),
            BotCommand("help", "Show help"),
            BotCommand("clear", "Clear memory"),
            BotCommand("id", "Show your user ID")
        ])

    except BaseException:

        await memory_context.__aexit__(
            None, None, None
        )

        raise

    application.bot_data["memory_context"] = (
        memory_context
    )

    logger.info("AI Agent initialized.")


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
        "سلام! من دستیار هوشمند شما هستم.\n\n"
        "می‌توانید سوالات خود را از من بپرسید.\n"
        "من قابلیت استفاده از ابزارها و حافظه را دارم.\n\n"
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
        "قابلیت‌های دستیار هوشمند:\n\n"
        "• پاسخ به سوالات عمومی\n"
        "• انجام محاسبات ریاضی\n"
        "• دریافت تاریخ و ساعت ایران\n"
        "• دریافت اطلاعات آب‌وهوا\n"
        "• به خاطر سپردن مکالمات\n\n"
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

async def send_long_message(message, text: str):

    chunk_size = 2000

    for start_index in range(
        0,
        len(text),
        chunk_size
    ):

        chunk = text[
            start_index:start_index + chunk_size
        ]

        await message.reply_text(chunk)


# =========================
# Main AI Message Handler
# =========================

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not is_authorized(update):

        await update.message.reply_text(
            "شما مجوز استفاده از این ربات را ندارید."
        )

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

    typing_task = asyncio.create_task(
        keep_typing(
            context,
            update.effective_chat.id
        )
    )

    try:

        response = await agent.achat(
            message=user_message,
            user_id=user_id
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

    finally:

        typing_task.cancel()

        with suppress(asyncio.CancelledError):
            await typing_task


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

    logger.info("Telegram bot started.")

    application.run_polling(
        allowed_updates=["message"]
    )


if __name__ == "__main__":

    main()
