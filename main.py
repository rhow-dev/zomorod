import os
import sqlite3
import subprocess
import sys

try:
    import telegram
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-telegram-bot==21.6"])

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

# فقط در ریپوی Private نگه دار
BOT_TOKEN = "توکن_جدید_اینجا"
ADMIN_ID = 9114798770
SUPPORT = "Loser_ing"
REF_LINK = ""  # لینک دعوت کاریزمای خودت

TOKEN = os.getenv("BOT_TOKEN") or BOT_TOKEN
DB = os.getenv("DB_PATH", "zomorod.db")

db = sqlite3.connect(DB)
db.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT)")

TEXTS = {
    "home": "سلام دوست خوبم ❤️\n\n"
            "من کاریزما رو معرفی می‌کنم. اگه با لینک من ثبت‌نام کنی، ممکنه من پاداش بگیرم.\n"
            "خودت هم می‌تونی طبق شرایط رسمی لینک دعوت بگیری. "
            "این استخدام نیست، حقوق ثابت نداره و درآمدی تضمین نمیشه.\n"
            "سؤالی داشتی پیام بده: @Loser_ing",
    "terms": "📋 شرایط پاداش\n\n"
             "• حقوق ثابت یا درآمد تضمینی وجود نداره.\n"
             "• پاداش فقط با برقرار شدن شرایط برنامه پرداخت میشه.\n"
             "• مبلغ و شرایط رو از صفحه رسمی کاریزما بررسی کن.",
    "faq": "❓ سؤال‌های پرتکرار\n\n"
           "هزینه عضویت در ربات؟ رایگانه.\n"
           "رمز کارت یا کد پیامکی لازمه؟ نه، به هیچ‌کس نده.\n"
           "سرمایه‌گذاری سود قطعی داره؟ نه، می‌تونه ریسک داشته باشه.",
}


def menu():
    link = (Btn("🔗 ثبت‌نام با لینک دعوت", url=REF_LINK) if REF_LINK
            else Btn("🔗 لینک دعوت (به‌زودی)", callback_data="home"))
    return Kb([
        [link],
        [Btn("📋 شرایط پاداش", callback_data="terms"),
         Btn("❓ سؤالات", callback_data="faq")],
        [Btn("💬 پشتیبانی", url=f"https://t.me/{SUPPORT}")],
        [Btn("🏠 منوی اصلی", callback_data="home")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    with db:
        db.execute("INSERT OR REPLACE INTO users VALUES(?,?)", (u.id, u.full_name))
    await update.message.reply_text(TEXTS["home"], reply_markup=menu())


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    text = TEXTS[q.data]
    if q.message.text != text:
        await q.edit_message_text(text, reply_markup=menu())


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    await update.message.reply_text(f"👥 تعداد کاربران: {count}")


async def send_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    parts = update.message.text.split(maxsplit=1)
    if len(parts) < 2:
        await update.message.reply_text("بنویس: /send متن پیام")
        return
    sent = 0
    for (uid,) in db.execute("SELECT id FROM users").fetchall():
        try:
            await context.bot.send_message(uid, parts[1])
            sent += 1
        except Exception:
            pass
    await update.message.reply_text(f"✅ برای {sent} نفر ارسال شد.")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("send", send_all))
    app.add_handler(CallbackQueryHandler(button))
    app.run_polling()


if __name__ == "__main__":
    main()
