import logging
import sqlite3
import asyncio

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# تنظیمات ربات
BOT_TOKEN = "9192419873:AAEWLSJg5aiaBdXZCi-XYW5OKefKInB3QIk"
ADMIN_ID = 9114798770
ADMIN_USERNAME = "@Loser_ing"
BOT_NAME = "مجموعه زمرد"

logging.basicConfig(level=logging.INFO)

# دیتابیس
def init_db():
    conn = sqlite3.connect("zomorod.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT
        )
    """)
    conn.commit()
    conn.close()


def register_user(user):
    conn = sqlite3.connect("zomorod.db")
    conn.execute(
        "INSERT OR IGNORE INTO users VALUES (?, ?)",
        (user.id, user.username or "")
    )
    conn.commit()
    conn.close()


def user_count():
    conn = sqlite3.connect("zomorod.db")
    count = conn.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]
    conn.close()
    return count


# منوی اصلی
MENU = ReplyKeyboardMarkup(
    [
        ["👤 حساب کاربری", "🎁 دعوت از دوستان"],
        ["📊 آمار مجموعه", "📚 راهنما"],
        ["☎️ پشتیبانی", "ℹ️ درباره زمرد"]
    ],
    resize_keyboard=True
)


# شروع ربات
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    register_user(user)

    await update.message.reply_text(
        f"💚 سلام {user.first_name} عزیز!\n\n"
        f"به ربات {BOT_NAME} خوش آمدید.\n\n"
        "لطفاً از منوی زیر گزینه موردنظر خود را انتخاب کنید.",
        reply_markup=MENU
    )


# مدیریت دکمه‌ها
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    text = update.message.text

    if text == "👤 حساب کاربری":

        await update.message.reply_text(
            "👤 اطلاعات حساب شما\n\n"
            f"نام: {user.first_name}\n"
            f"آیدی عددی: {user.id}\n"
            f"یوزرنیم: @{user.username or 'ندارد'}"
        )

    elif text == "🎁 دعوت از دوستان":

        bot = await context.bot.get_me()

        link = f"https://t.me/{bot.username}?start={user.id}"

        await update.message.reply_text(
            "🎁 لینک دعوت اختصاصی شما:\n\n"
            f"{link}"
        )

    elif text == "📊 آمار مجموعه":

        await update.message.reply_text(
            f"📊 آمار مجموعه زمرد\n\n"
            f"👥 تعداد کاربران: {user_count()}"
        )

    elif text == "📚 راهنما":

        await update.message.reply_text(
            "📚 راهنمای ربات زمرد\n\n"
            "از طریق منوی اصلی می‌توانید به بخش‌های مختلف دسترسی داشته باشید."
        )

    elif text == "☎️ پشتیبانی":

        await update.message.reply_text(
            f"☎️ ارتباط با پشتیبانی:\n{ADMIN_USERNAME}"
        )

    elif text == "ℹ️ درباره زمرد":

        await update.message.reply_text(
            "💚 مجموعه زمرد\n\n"
            "ربات رسمی مجموعه زمرد\n"
            f"مدیریت: {ADMIN_USERNAME}"
        )

    else:

        await update.message.reply_text(
            "لطفاً از منوی اصلی استفاده کنید.",
            reply_markup=MENU
        )


# پنل مدیریت
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    await update.message.reply_text(
        "🛠 پنل مدیریت زمرد\n\n"
        f"👥 تعداد کاربران: {user_count()}\n"
        f"👤 آیدی مدیر: {ADMIN_ID}"
    )


# اجرای ربات
async def main():

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            buttons
        )
    )

    print("ZOMOROD BOT STARTED")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
