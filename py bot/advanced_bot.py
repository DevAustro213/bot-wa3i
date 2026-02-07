
import asyncio
import logging
import sqlite3
import json
import random
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.error import Conflict
import pytz
import sys

# Ensure console uses UTF-8 encoding (avoids UnicodeEncodeError on Windows)
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except Exception:
        pass

# استيراد الإعدادات
try:
    from config import *
except ImportError:
    # الإعدادات الافتراضية
    BOT_TOKEN = "8585802102:AAGyzTF-BdpzHKm0mHxg0yUuUgiAldyt49M"
    CHANNEL_ID = "@gergergergerggege"
    CHANNEL_LINK = "https://t.me/gergergergerggege"
    ADMIN_ID = 7813724074
    TIMEZONE = "Asia/Riyadh"

# Workaround: on some Python versions Application objects are not weakref-able
# which causes JobQueue.set_application to fail (TypeError: cannot create weak reference).
# We monkey-patch JobQueue.set_application to store a strong reference instead.
try:
    from telegram.ext import JobQueue

    def _jobqueue_set_application_strong(self, application):
        self._application = application

    JobQueue.set_application = _jobqueue_set_application_strong
except Exception:
    # If import fails or monkey-patch not needed, continue silently
    pass

# ═══════════════════════════════════════════════════════════════
# إعدادات التسجيل
# ═══════════════════════════════════════════════════════════════

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# قاعدة البيانات
# ═══════════════════════════════════════════════════════════════

class Database:
    def __init__(self, db_name="bot_database.db"):
        self.db_name = db_name
        self.init_db()

    def init_db(self):
        """تهيئة قاعدة البيانات"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        # جدول المشتركين
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscribers (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                join_date TEXT,
                notifications_enabled INTEGER DEFAULT 1
            )
        """)

        # جدول الإحصائيات
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stats (
                date TEXT PRIMARY KEY,
                new_subscribers INTEGER DEFAULT 0,
                active_users INTEGER DEFAULT 0
            )
        """)

        conn.commit()
        conn.close()

    def add_subscriber(self, user_id, username, first_name):
        """إضافة مشترك جديد"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO subscribers (user_id, username, first_name, join_date, notifications_enabled)
            VALUES (?, ?, ?, ?, 1)
        """, (user_id, username, first_name, datetime.now().strftime('%Y-%m-%d')))

        conn.commit()
        conn.close()

    def get_all_subscribers(self):
        """جلب جميع المشتركين"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute("SELECT user_id FROM subscribers WHERE notifications_enabled = 1")
        subscribers = [row[0] for row in cursor.fetchall()]

        conn.close()
        return subscribers

    def get_stats(self):
        """جلب الإحصائيات"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM subscribers")
        total = cursor.fetchone()[0]

        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("SELECT COUNT(*) FROM subscribers WHERE join_date = ?", (today,))
        today_count = cursor.fetchone()[0]

        conn.close()
        return total, today_count

# إنشاء كائن قاعدة البيانات
db = Database()

# ═══════════════════════════════════════════════════════════════
# المحتوى الديني والتنموي
# ═══════════════════════════════════════════════════════════════

AZKAR_CONTENT = {
    "morning": """
🌅 *أذكار الصباح* 🌅

🤲 *أصبحنا وأصبح الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير*

🌟 *اللهم بك أصبحنا، وبك أمسينا، وبك نحيا، وبك نموت، وإليك النشور*

✨ *اللهم ما أصبح بي من نعمة أو بأحد من خلقك فمنك وحدك لا شريك لك، فلك الحمد ولك الشكر*

🛡️ *بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء، وهو السميع العليم* (ثلاث مرات)

📿 *أعوذ بكلمات الله التامات من شر ما خلق* (ثلاث مرات)

💫 *اللهم إني أسألك علماً نافعاً، ورزقاً طيباً، وعملاً متقبلاً*

🌸 *صباح الخير والبركة والرضا من الله* 🌸
    """,

    "evening": """
🌙 *أذكار المساء* 🌙

🤲 *أمسينا وأمسى الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير*

🌟 *اللهم بك أمسينا، وبك أصبحنا، وبك نحيا، وبك نموت، وإليك المصير*

✨ *اللهم ما أمسى بي من نعمة أو بأحد من خلقك فمنك وحدك لا شريك لك، فلك الحمد ولك الشكر*

🛡️ *بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء، وهو السميع العليم* (ثلاث مرات)

📿 *أعوذ بكلمات الله التامات من شر ما خلق* (ثلاث مرات)

💫 *اللهم إني أسألك خير هذه الليلة: فتحها، ونصيبها، ونورها، وبركتها، وهداها*

🌸 *مساء الخير والمغفرة والرحمة من الله* 🌸
    """
}

QUOTES = [
    """
💎 *اقتباس اليوم* 💎

🌟 *"النجاح ليس مفتاح السعادة، بل السعادة هي مفتاح النجاح"*

📚 _هيرمان هيس_
    """,
    """
💎 *اقتباس اليوم* 💎

🌟 *"من يزرع الريح يحصد العاصفة، ومن يزرع الخير يحصد السعادة"*

📚 _حكمة عربية_
    """,
    """
💎 *اقتباس اليوم* 💎

🌟 *"التغيير يبدأ من الداخل، فلا تنتظر أن يغيرك أحد"*

📚 _باولو كويلو_
    """,
    """
💎 *اقتباس اليوم* 💎

🌟 *"اقرأ كأنك ستعيش مئة عام، واعمل كأنك ستموت غداً"*

📚 _جون ويسلي_
    """,
    """
💎 *اقتباس اليوم* 💎

🌟 *"العقل السليم في الجسم السليم"*

📚 _أرسطو_
    """
]

# ═══════════════════════════════════════════════════════════════
# لوحات المفاتيح
# ═══════════════════════════════════════════════════════════════

def get_subscription_keyboard():
    """لوحة الاشتراك الإجباري"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 اشترك في القناة الآن", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data='verify_subscription')],
        [InlineKeyboardButton("🔄 تحديث", callback_data='refresh_check')]
    ])

def get_main_menu_keyboard():
    """القائمة الرئيسية"""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📿 أذكار الصباح", callback_data='morning_azkar'),
            InlineKeyboardButton("🌙 أذكار المساء", callback_data='evening_azkar')
        ],
        [
            InlineKeyboardButton("💎 اقتباس اليوم", callback_data='daily_quote'),
            InlineKeyboardButton("📚 آخر المنشورات", callback_data='latest_posts')
        ],
        [
            InlineKeyboardButton("⚙️ الإعدادات", callback_data='settings'),
            InlineKeyboardButton("📊 إحصائياتي", callback_data='my_stats')
        ],
        [
            InlineKeyboardButton("📢 زيارة القناة", url=CHANNEL_LINK),
            InlineKeyboardButton("📤 مشاركة البوت", callback_data='share_bot')
        ]
    ])

def get_settings_keyboard():
    """لوحة الإعدادات"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔔 تفعيل التذكيرات", callback_data='enable_notif')],
        [InlineKeyboardButton("🔕 إلغاء التذكيرات", callback_data='disable_notif')],
        [InlineKeyboardButton("⬅️ رجوع للقائمة", callback_data='back_to_main')]
    ])

# ═══════════════════════════════════════════════════════════════
# دوال التحقق
# ═══════════════════════════════════════════════════════════════

async def check_user_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """التحقق من اشتراك المستخدم - اختياري"""
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        status = member.status
        return status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.warning(f"تحذير: لم يتمكن من التحقق من الاشتراك: {e}")
        # في حالة الخطأ، ندع المستخدم يستخدم البوت بدون إلزام
        return True

# ═══════════════════════════════════════════════════════════════
# معالجات الأوامر
# ═══════════════════════════════════════════════════════════════

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر البدء مع التحقق من الاشتراك"""
    user = update.effective_user

    # التحقق من الاشتراك
    is_subscribed = await check_user_subscription(user.id, context)

    if not is_subscribed:
        await update.message.reply_text(
            f"""
⚠️ *عذراً عزيزي* {user.first_name} ⚠️

🔒 للاستفادة من خدماتي، يجب *الاشتراك في قناتنا* أولاً:

{CHANNEL_LINK}

✨ القناة مليئة بمحتوى قيّم في:
• تطوير الذات 📈
• التكنولوجيا 💻
• الاقتباسات الملهمة 💎
• التذكير الديني 📿

🎯 *اشترك الآن واضغط تحقق!*
            """,
            reply_markup=get_subscription_keyboard(),
            parse_mode='Markdown'
        )
        return

    # حفظ المشترك
    db.add_subscriber(user.id, user.username, user.first_name)

    # رسالة الترحيب
    welcome_msg = f"""
🎊 *أهلًا بك يا* {user.first_name}! 🎊

🤖 أنا رفيقك في رحلة *تطوير الذات* و*النجاح*

📚 *ما أقدمه لك:*
• 🔔 تذكير يومي بأذكار الصباح والمساء
• 📰 إشعارات فورية لمنشورات قناتنا
• 💎 اقتباسات ملهمة ومحفزة
• 🧠 نصائح تقنية وتنموية
• 🎯 محتوى يصنع الفرق في حياتك

🌟 *لنبدأ الرحلة معاً!* 🌟

🚀 *استخدم الأزرار أدناه للتنقل:*
    """

    await update.message.reply_text(
        welcome_msg,
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )

async def verify_subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج التحقق من الاشتراك"""
    query = update.callback_query
    await query.answer()

    user = query.from_user
    is_subscribed = await check_user_subscription(user.id, context)

    if is_subscribed:
        db.add_subscriber(user.id, user.username, user.first_name)

        await query.edit_message_text(
            f"""
✅ *تم التحقق بنجاح!* ✅

🎉 أهلًا بك في عائلتنا يا {user.first_name}! 

🤖 أنا رفيقك في رحلة *تطوير الذات* و*النجاح*

📚 *ما أقدمه لك:*
• 🔔 تذكير يومي بأذكار الصباح والمساء
• 📰 إشعارات فورية لمنشورات قناتنا
• 💎 اقتباسات ملهمة ومحفزة
• 🧠 نصائح تقنية وتنموية

🌟 *لنبدأ الرحلة معاً!* 🌟
            """,
            reply_markup=get_main_menu_keyboard(),
            parse_mode='Markdown'
        )
    else:
        await query.answer(
            "❌ لم يتم الاشتراك بعد! اشترك أولاً ثم اضغط تحقق",
            show_alert=True
        )

# ═══════════════════════════════════════════════════════════════
# معالجات الأزرار
# ═══════════════════════════════════════════════════════════════

async def morning_azkar_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أذكار الصباح"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        AZKAR_CONTENT["morning"],
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard()
    )

async def evening_azkar_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أذكار المساء"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        AZKAR_CONTENT["evening"],
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard()
    )

async def daily_quote_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اقتباس عشوائي"""
    query = update.callback_query
    await query.answer()

    quote = random.choice(QUOTES)

    await query.message.reply_text(
        quote,
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard()
    )

async def latest_posts_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """آخر المنشورات"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        f"""
📰 *آخر المنشورات في قناتنا* 📰

🆕 *تم نشر محتوى جديد!*

🔗 {CHANNEL_LINK}

🎯 *تصفح القناة لمشاهدة:*
• 📱 آخر الأخبار التقنية
• 🧠 نصائح تطوير الذات
• 📿 تذكير ديني
• 💎 اقتباسات ملهمة

✨ *لا تفوت الفرصة!* ✨
        """,
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard()
    )

async def settings_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """الإعدادات"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        """
⚙️ *الإعدادات* ⚙️

🎛 *اختر ما يناسبك:*

• 🔔 تفعيل/إلغاء تذكيرات الأذكار
• 📊 إحصائيات البوت
• 📝 تعديل البيانات

✨ *نحن هنا لخدمتك!*
        """,
        parse_mode='Markdown',
        reply_markup=get_settings_keyboard()
    )

async def back_to_main_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """العودة للرئيسية"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        """
🏠 *القائمة الرئيسية* 🏠

🚀 *اختر ما تحتاجه:*
        """,
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )

async def enable_notif_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تفعيل التذكيرات"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    conn = sqlite3.connect(db.db_name)
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE subscribers SET notifications_enabled = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        
        await query.edit_message_text(
            """
✅ *تم تفعيل التذكيرات!*

🔔 سوف تتلقى تذكيرات يومية من الآن فصاعداً

🌅 أذكار الصباح: 6:00 صباحاً
🌙 أذكار المساء: 6:00 مساءً

(التوقيت حسب توقيت مكة المكرمة)
            """,
            reply_markup=get_settings_keyboard(),
            parse_mode='Markdown'
        )
    finally:
        conn.close()

async def disable_notif_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إلغاء التذكيرات"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    conn = sqlite3.connect(db.db_name)
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE subscribers SET notifications_enabled = 0 WHERE user_id = ?", (user_id,))
        conn.commit()
        
        await query.edit_message_text(
            f"""
🔕 *تم إلغاء التذكيرات!*

❌ لن تتلقى تذكيرات من الآن فصاعداً

📢 يمكنك زيارة القناة مباشرة للحصول على الأذكار:
{CHANNEL_LINK}

☑️ إذا غيرت رأيك، عد لـ الإعدادات وفعّل التذكيرات مجدداً
            """,
            reply_markup=get_settings_keyboard(),
            parse_mode='Markdown'
        )
    finally:
        conn.close()

async def my_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إحصائيات المستخدم"""
    query = update.callback_query
    await query.answer()

    user = query.from_user
    
    await query.message.reply_text(
        f"""
📊 *إحصائياتك الشخصية* 📊

👤 الاسم: {user.first_name}
🆔 معرفك: @{user.username if user.username else 'لا يوجد'}
⏰ انضممت: {datetime.now().strftime('%Y-%m-%d')}

📈 *نشاطك:*
• ✅ مشترك نشط
• 🔔 التذكيرات: مفعلة
• 💬 الرسائل: منتظمة

🎯 *نصيحة:* تابع قناتنا للحصول على محتوى جديد يوميًا!

📢 {CHANNEL_LINK}
        """,
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )


async def global_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """معالج أخطاء عام لتقليل رسائل Conflict المزعجة"""
    err = context.error
    if isinstance(err, Conflict):
        logger.warning(f"تم تجاهل Conflict من Telegram: {err}")
        return
    logger.exception("Unhandled exception: %s", err)

async def share_bot_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مشاركة البوت"""
    query = update.callback_query
    await query.answer()

    bot_username = (await context.bot.get_me()).username

    await query.message.reply_text(
        f"""
📤 *شارك البوت مع الآخرين!* 📤

🚀 انسخ الرابط التالي وشاركه مع أصدقائك:

`https://t.me/{bot_username}`

💝 *فوائد البوت:*
• ✨ تذكير يومي بأذكار الصباح والمساء
• 📿 محتوى ديني قيّم
• 💎 اقتباسات ملهمة
• 🧠 نصائح تنموية
• 📰 تحديثات من القناة المتخصصة

🌟 *ساعد الآخرين في الاستفادة من هذا البوت!* 🌟
        """,
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )

# ═══════════════════════════════════════════════════════════════
# المهام المجدولة
# ═══════════════════════════════════════════════════════════════

async def scheduled_morning_azkar(context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار الصباح"""
    subscribers = db.get_all_subscribers()

    for user_id in subscribers:
        try:
            # أذكار الصباح
            await context.bot.send_message(
                chat_id=user_id,
                text=AZKAR_CONTENT["morning"],
                parse_mode='Markdown'
            )

            # رسالة فرح
            await context.bot.send_message(
                chat_id=user_id,
                text=f"""
🌟 *صباح التفاؤل والأمل!* 🌟

💪 ابدأ يومك بذكر الله، وسترى العجب في حياتك!

🎯 *هل زرت قناتنا اليوم؟* 
📢 {CHANNEL_LINK}

✨ *يومك سعيد بإذن الله* ✨
                """,
                parse_mode='Markdown'
            )

            await asyncio.sleep(0.1)  # تجنب الحظر
        except Exception as e:
            logger.error(f"خطأ في إرسال أذكار الصباح لـ {user_id}: {e}")

async def scheduled_evening_azkar(context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار المساء"""
    subscribers = db.get_all_subscribers()

    for user_id in subscribers:
        try:
            # أذكار المساء
            await context.bot.send_message(
                chat_id=user_id,
                text=AZKAR_CONTENT["evening"],
                parse_mode='Markdown'
            )

            # رسالة فرح
            await context.bot.send_message(
                chat_id=user_id,
                text=f"""
🌙 *مساء الهدوء والسكينة!* 🌙

🤲 اختم يومك بذكر الله، وانمَ مطمئناً

🎯 *تذكر:* كل لحظة تقربك من الله هي استثمار في آخرتك

📢 {CHANNEL_LINK}

✨ *ليلة سعيدة* ✨
                """,
                parse_mode='Markdown'
            )

            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"خطأ في إرسال أذكار المساء لـ {user_id}: {e}")

# ═══════════════════════════════════════════════════════════════
# أوامر المشرف
# ═══════════════════════════════════════════════════════════════

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إحصائيات البوت"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔️ هذا الأمر للمشرف فقط!")
        return

    total, today = db.get_stats()

    await update.message.reply_text(
        f"""
📊 *إحصائيات البوت* 📊

👥 إجمالي المشتركين: *{total}*
📈 مشتركين جدد اليوم: *{today}*
📅 التاريخ: {datetime.now().strftime('%Y-%m-%d')}
⏰ الوقت: {datetime.now().strftime('%H:%M')}

✨ *البوت يعمل بنجاح!* ✨
        """,
        parse_mode='Markdown'
    )

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إرسال رسالة للجميع"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔️ هذا الأمر للمشرف فقط!")
        return

    if not context.args:
        await update.message.reply_text("📝 استخدم: /broadcast رسالتك هنا")
        return

    message = ' '.join(context.args)
    subscribers = db.get_all_subscribers()
    count = 0

    for user_id in subscribers:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"📢 *إشعار من المشرف* 📢\n\n{message}",
                parse_mode='Markdown'
            )
            count += 1
            await asyncio.sleep(0.1)
        except:
            pass

    await update.message.reply_text(f"✅ تم الإرسال لـ {count} مشترك")

# ═══════════════════════════════════════════════════════════════
# الدالة الرئيسية
# ═══════════════════════════════════════════════════════════════

def main():
    """تشغيل البوت"""
    application = Application.builder().token(BOT_TOKEN).build()

    # الأوامر
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("broadcast", broadcast_command))

    # معالجات الأزرار
    application.add_handler(CallbackQueryHandler(verify_subscription_callback, pattern='^verify_subscription$'))
    application.add_handler(CallbackQueryHandler(morning_azkar_handler, pattern='^morning_azkar$'))
    application.add_handler(CallbackQueryHandler(evening_azkar_handler, pattern='^evening_azkar$'))
    application.add_handler(CallbackQueryHandler(daily_quote_handler, pattern='^daily_quote$'))
    application.add_handler(CallbackQueryHandler(latest_posts_handler, pattern='^latest_posts$'))
    application.add_handler(CallbackQueryHandler(settings_handler, pattern='^settings$'))
    application.add_handler(CallbackQueryHandler(back_to_main_handler, pattern='^back_to_main$'))
    application.add_handler(CallbackQueryHandler(enable_notif_handler, pattern='^enable_notif$'))
    application.add_handler(CallbackQueryHandler(disable_notif_handler, pattern='^disable_notif$'))
    application.add_handler(CallbackQueryHandler(my_stats_handler, pattern='^my_stats$'))
    application.add_handler(CallbackQueryHandler(share_bot_handler, pattern='^share_bot$'))

    # سجل معالج الأخطاء العام
    application.add_error_handler(global_error_handler)

    # المهام المجدولة
    job_queue = application.job_queue

    try:
        # أذكار الصباح - 6:00 صباحاً بتوقيت مكة
        job_queue.run_daily(
            scheduled_morning_azkar,
            time=time(hour=6, minute=0, tzinfo=pytz.timezone(TIMEZONE))
        )

        # أذكار المساء - 6:00 مساءً بتوقيت مكة
        job_queue.run_daily(
            scheduled_evening_azkar,
            time=time(hour=18, minute=0, tzinfo=pytz.timezone(TIMEZONE))
        )
    except Exception as e:
        logger.warning(f"تحذير: لم يتمكن من إعداد المهام المجدولة: {e}")

    print("Bot is running...")
    print("Ready to serve subscribers.")

    application.run_polling()

if __name__ == "__main__":
    main()