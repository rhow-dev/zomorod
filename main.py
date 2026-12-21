import sqlite3
import random
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ---------------- تنظیمات ----------------

BOT_TOKEN = "9192419873:AAEWLSJg5aiaBdXZCi-XYW5OKefKInB3QIk"
ADMIN_ID = 9114798770
ADMIN_USERNAME = "@Loser_ing"

BOT_NAME = "مجموعه زمرد"
DB_NAME = "zomorod.db"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ---------------- دیتابیس ----------------

db = sqlite3.connect(DB_NAME, check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    code TEXT UNIQUE,
    inviter_code TEXT,
    approved INTEGER DEFAULT 0,
    level TEXT DEFAULT 'تازه‌وارد'
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS salary_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    status TEXT DEFAULT 'در انتظار بررسی'
)
""")

db.commit()


def get_user(user_id):
    cursor.execute(
        "SELECT * FROM users WHERE user_id = ?",
        (user_id,)
    )
    return cursor.fetchone()


def create_user(user_id, username):
    user = get_user(user_id)

    if user:
        return user

    while True:
        code = str(random.randint(10000, 99999))
        cursor.execute(
            "SELECT user_id FROM users WHERE code = ?",
            (code,)
        )
        if not cursor.fetchone():
            break

    cursor.execute("""
        INSERT INTO users (user_id, username, code)
        VALUES (?, ?, ?)
    """, (user_id, username, code))

    db.commit()
    return get_user(user_id)


def approved_referrals(code):
    cursor.execute("""
        SELECT COUNT(*)
        FROM users
        WHERE inviter_code = ?
        AND approved = 1
    """, (code,))

    return cursor.fetchone()[0]


def main_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["👤 حساب کاربری", "🆔 کد اختصاصی"],
            ["👥 ثبت کد معرف", "💼 شروع همکاری"],
            ["💰 درخواست پورسانت", "📊 آمار من"],
            ["📞 پشتیبانی"],
        ],
        resize_keyboard=True
    )


# ---------------- شروع ربات ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    create_user(user.id, user.username or "بدون آیدی")

    await update.message.reply_text(
        f"🌿 به ربات {BOT_NAME} خوش آمدید.\n\n"
        "از منوی زیر بخش موردنظر خود را انتخاب کنید.",
        reply_markup=main_keyboard()
    )


# ---------------- مدیریت پیام‌ها ----------------

async def messages(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user
    text = update.message.text

    data = create_user(user.id, user.username or "بدون آیدی")

    # ثبت کد معرف
    if context.user_data.get("waiting_referral"):

        context.user_data["waiting_referral"] = False
        code = text.strip()

        if data[3]:
            await update.message.reply_text(
                "⚠️ قبلاً کد معرف ثبت کرده‌اید."
            )
            return

        cursor.execute(
            "SELECT user_id FROM users WHERE code = ?",
            (code,)
        )
        inviter = cursor.fetchone()

        if not inviter:
            await update.message.reply_text(
                "❌ این کد معرف معتبر نیست."
            )
            return

        if inviter[0] == user.id:
            await update.message.reply_text(
                "❌ نمی‌توانید کد اختصاصی خودتان را ثبت کنید."
            )
            return

        cursor.execute("""
            UPDATE users
            SET inviter_code = ?
            WHERE user_id = ?
        """, (code, user.id))

        db.commit()

        await update.message.reply_text(
            "✅ کد معرف شما ثبت شد.\n"
            "پس از بررسی و تأیید مدیر، در آمار معرف محاسبه می‌شوید."
        )

        try:
            await context.bot.send_message(
                ADMIN_ID,
                f"📥 ثبت کد معرف جدید\n\n"
                f"👤 کاربر: {user.id}\n"
                f"🆔 کد معرف: {code}"
            )
        except Exception:
            pass

        return

    # پشتیبانی
    if context.user_data.get("waiting_support"):

        context.user_data["waiting_support"] = False

        await context.bot.send_message(
            ADMIN_ID,
            f"📩 پیام پشتیبانی جدید\n\n"
            f"👤 کاربر: {user.id}\n"
            f"📝 پیام:\n{text}"
        )

        await update.message.reply_text(
            "✅ پیام شما برای پشتیبانی ارسال شد."
        )
        return

    # کد اختصاصی
    if text == "🆔 کد اختصاصی":

        await update.message.reply_text(
            f"🆔 کد اختصاصی شما:\n\n"
            f"`{data[2]}`",
            parse_mode="Markdown"
        )
        return

    # حساب کاربری
    elif text == "👤 حساب کاربری":

        status = "تأیید شده ✅" if data[4] else "در انتظار تأیید ⏳"

        await update.message.reply_text(
            f"👤 حساب کاربری شما\n\n"
            f"🆔 شناسه: {user.id}\n"
            f"🔢 کد اختصاصی: {data[2]}\n"
            f"⭐ سطح: {data[5]}\n"
            f"📌 وضعیت: {status}"
        )
        return

    # ثبت کد معرف
    elif text == "👥 ثبت کد معرف":

        if data[3]:
            await update.message.reply_text(
                "⚠️ کد معرف شما قبلاً ثبت شده است."
            )
            return

        context.user_data["waiting_referral"] = True

        await update.message.reply_text(
            "لطفاً کد اختصاصی معرف خود را ارسال کنید:"
        )
        return

    # شروع همکاری
    elif text == "💼 شروع همکاری":

        await update.message.reply_text(
            "💼 شرایط همکاری با مجموعه زمرد\n\n"
            "برای اطلاع از شرایط، وظایف، نحوه محاسبه پورسانت "
            "و قوانین همکاری، با مدیر مجموعه در ارتباط باشید.\n\n"
            f"👤 مدیر: {ADMIN_USERNAME}\n\n"
            "⚠️ تأیید همکاری و میزان پورسانت پس از بررسی مدیر مشخص می‌شود."
        )
        return

    # آمار
    elif text == "📊 آمار من":

        count = approved_referrals(data[2])

        await update.message.reply_text(
            f"📊 آمار حساب شما\n\n"
            f"👥 معرفی‌های تأییدشده: {count}\n"
            f"⭐ سطح فعلی: {data[5]}"
        )
        return

    # درخواست پورسانت
    elif text == "💰 درخواست پورسانت":

        if not data[4]:
            await update.message.reply_text(
                "⏳ حساب شما هنوز توسط مدیر تأیید نشده است."
            )
            return

        count = approved_referrals(data[2])

        if count == 0:
            await update.message.reply_text(
                "هنوز معرفی تأییدشده‌ای در حساب شما ثبت نشده است."
            )
            return

        cursor.execute("""
            INSERT INTO salary_requests (user_id)
            VALUES (?)
        """, (user.id,))

        request_id = cursor.lastrowid
        db.commit()

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ ثبت پرداخت",
                    callback_data=f"paid:{request_id}"
                )
            ]
        ])

        await context.bot.send_message(
            ADMIN_ID,
            f"💰 درخواست جدید بررسی پورسانت\n\n"
            f"👤 کاربر: {user.id}\n"
            f"🆔 کد اختصاصی: {data[2]}\n"
            f"👥 معرفی تأییدشده: {count}\n"
            f"📌 شماره درخواست: {request_id}",
            reply_markup=keyboard
        )

        await update.message.reply_text(
            "✅ درخواست شما برای بررسی به مدیر ارسال شد."
        )
        return

    # پشتیبانی
    elif text == "📞 پشتیبانی":

        context.user_data["waiting_support"] = True

        await update.message.reply_text(
            "📩 پیام خود را ارسال کنید تا برای مدیر فرستاده شود:"
        )
        return

    else:
        await update.message.reply_text(
            "لطفاً از دکمه‌های منو استفاده کنید.",
            reply_markup=main_keyboard()
        )


# ---------------- پنل مدیریت ----------------

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != ADMIN_ID:
        return

    keyboard = ReplyKeyboardMarkup(
        [
            ["📋 کاربران در انتظار"],
            ["📊 آمار کل"],
            ["🏠 منوی اصلی"],
        ],
        resize_keyboard=True
    )

    await update.message.reply_text(
        "⚙️ پنل مدیریت مجموعه زمرد",
        reply_markup=keyboard
    )


async def admin_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != ADMIN_ID:
        return

    text = update.message.text

    if text == "📋 کاربران در انتظار":

        cursor.execute("""
            SELECT user_id, username, code
            FROM users
            WHERE approved = 0
        """)

        users = cursor.fetchall()

        if not users:
            await update.message.reply_text(
                "کاربر در انتظار تأیید وجود ندارد."
            )
            return

        for item in users:

            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "✅ تأیید",
                        callback_data=f"approve:{item[0]}"
                    ),
                    InlineKeyboardButton(
                        "❌ رد",
                        callback_data=f"reject:{item[0]}"
                    )
                ]
            ])

            await update.message.reply_text(
                f"👤 کاربر: {item[0]}\n"
                f"📛 نام کاربری: {item[1]}\n"
                f"🆔 کد: {item[2]}",
                reply_markup=keyboard
            )

    elif text == "📊 آمار کل":

        cursor.execute("SELECT COUNT(*) FROM users")
        total = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM users WHERE approved = 1"
        )
        approved = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM salary_requests "
            "WHERE status = 'در انتظار بررسی'"
        )
        requests = cursor.fetchone()[0]

        await update.message.reply_text(
            f"📊 آمار مجموعه زمرد\n\n"
            f"👥 کل کاربران: {total}\n"
            f"✅ کاربران تأییدشده: {approved}\n"
            f"💰 درخواست‌های در انتظار بررسی: {requests}"
        )

    elif text == "🏠 منوی اصلی":

        await update.message.reply_text(
            "به منوی اصلی برگشتید.",
            reply_markup=main_keyboard()
        )


# ---------------- دکمه‌های مدیریت ----------------

async def admin_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        return

    action, value = query.data.split(":")
    value = int(value)

    if action == "approve":

        cursor.execute("""
            UPDATE users
            SET approved = 1
            WHERE user_id = ?
        """, (value,))

        db.commit()

        await query.edit_message_text(
            f"✅ کاربر {value} تأیید شد."
        )

        await context.bot.send_message(
            value,
            "✅ حساب شما توسط مدیر مجموعه زمرد تأیید شد."
        )

    elif action == "reject":

        cursor.execute("""
            UPDATE users
            SET approved = 0
            WHERE user_id = ?
        """, (value,))

        db.commit()

        await query.edit_message_text(
            f"❌ کاربر {value} رد شد."
        )

        await context.bot.send_message(
            value,
            "❌ درخواست همکاری شما تأیید نشد."
        )

    elif action == "paid":

        cursor.execute("""
            UPDATE salary_requests
            SET status = 'پرداخت شد'
            WHERE id = ?
        """, (value,))

        db.commit()

        cursor.execute(
            "SELECT user_id FROM salary_requests WHERE id = ?",
            (value,)
        )

        result = cursor.fetchone()

        if result:
            await context.bot.send_message(
                result[0],
                "✅ وضعیت درخواست شما توسط مدیر به‌روزرسانی شد."
            )

        await query.edit_message_text(
            f"✅ درخواست شماره {value} به‌عنوان پرداخت‌شده ثبت شد."
        )


# ---------------- اجرای ربات ----------------

def main():

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))

    app.add_handler(CallbackQueryHandler(admin_callbacks))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            admin_messages,
        ),
        group=0
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            messages,
        ),
        group=1
    )

    print("Zomorod Bot Started...")

    app.run_polling()


if __name__ == "__main__":
    main()
