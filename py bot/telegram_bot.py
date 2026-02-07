
import asyncio
import logging
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, JobQueue
import pytz

# ═══════════════════════════════════════════════════════════════
# إعدادات البوت - قم بتعديل هذه القيم
# ═══════════════════════════════════════════════════════════════

BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # ضع توكن البوت هنا من @BotFather
CHANNEL_ID = "@your_channel"  # معرف قناتك
CHANNEL_LINK = "https://t.me/your_channel"  # رابط قناتك

# ═══════════════════════════════════════════════════════════════
# الأذكار والأدعية
# ═══════════════════════════════════════════════════════════════

MORNING_AZKAR = """
🌅 *أذكار الصباح* 🌅

🤲 *أصبحنا وأصبح الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير*

🌟 *اللهم بك أصبحنا، وبك أمسينا، وبك نحيا، وبك نموت، وإليك النشور*

✨ *اللهم ما أصبح بي من نعمة أو بأحد من خلقك فمنك وحدك لا شريك لك، فلك الحمد ولك الشكر*

🛡️ *بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء، وهو السميع العليم* (ثلاث مرات)

📿 *أعوذ بكلمات الله التامات من شر ما خلق* (ثلاث مرات)

💫 *اللهم إني أسألك علماً نافعاً، ورزقاً طيباً، وعملاً متقبلاً*

🌸 *صباح الخير والبركة والرضا من الله* 🌸
"""

EVENING_AZKAR = """
🌙 *أذكار المساء* 🌙

🤲 *أمسينا وأمسى الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير*

🌟 *اللهم بك أمسينا، وبك أصبحنا، وبك نحيا، وبك نموت، وإليك المصير*

✨ *اللهم ما أمسى بي من نعمة أو بأحد من خلقك فمنك وحدك لا شريك لك، فلك الحمد ولك الشكر*

🛡️ *بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء، وهو السميع العليم* (ثلاث مرات)

📿 *أعوذ بكلمات الله التامات من شر ما خلق* (ثلاث مرات)

💫 *اللهم إني أسألك خير هذه الليلة: فتحها، ونصيبها، ونورها، وبركتها، وهداها*

🌸 *مساء الخير والمغفرة والرحمة من الله* 🌸
"""

WELCOME_MESSAGE = """
🎉 *أهلاً وسهلاً بك في عالم التميز!* 🎉

✨ أنا رفيقك في رحلة *تطوير الذات* و*النجاح* ✨

📚 *ما أقدمه لك:*
• 🔔 تذكير يومي بأذكار الصباح والمساء
• 📰 إشعارات فورية لمنشورات قناتنا
• 💎 اقتباسات ملهمة ومحفزة
• 🧠 نصائح تقنية وتنموية
• 🎯 محتوى يصنع الفرق في حياتك

🌟 *لنبدأ الرحلة معاً!* 🌟
"""

# ═══════════════════════════════════════════════════════════════
# إعدادات التسجيل
# ═══════════════════════════════════════════════════════════════

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# قائمة المشتركين (في البيئة الحقيقية استخدم قاعدة بيانات)
subscribers = set()

# ═══════════════════════════════════════════════════════════════
# دوال التحقق من الاشتراك
# ═══════════════════════════════════════════════════════════════

async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """التحقق من اشتراك المستخدم في القناة"""
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.error(f"Error checking subscription: {e}")
        return False

def get_subscription_keyboard():
    """إنشاء لوحة مفاتيح الاشتراك"""
    keyboard = [
        [InlineKeyboardButton("📢 اشترك في القناة", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data='check_sub')]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_main_keyboard():
    """اللوحة الرئيسية للمشتركين"""
    keyboard = [
        [InlineKeyboardButton("📿 أذكار الصباح", callback_data='morning'),
         InlineKeyboardButton("🌙 أذكار المساء", callback_data='evening')],
        [InlineKeyboardButton("📚 آخر المنشورات", callback_data='latest'),
         InlineKeyboardButton("💎 اقتباس اليوم", callback_data='quote')],
        [InlineKeyboardButton("⚙️ الإعدادات", callback_data='settings'),
         InlineKeyboardButton("📢 قناتنا", url=CHANNEL_LINK)]
    ]
    return InlineKeyboardMarkup(keyboard)

# ═══════════════════════════════════════════════════════════════
# معالجات الأوامر
# ═══════════════════════════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر البدء - التحقق من الاشتراك الإجباري"""
    user = update.effective_user
    user_id = user.id

    # التحقق من الاشتراك
    is_subscribed = await check_subscription(user_id, context)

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

    # إذا كان مشتركاً
    subscribers.add(user_id)

    welcome_msg = f"""
🎊 *أهلًا بك يا* {user.first_name}! 🎊

{WELCOME_MESSAGE}

🚀 *استخدم الأزرار أدناه للتنقل:*
    """

    await update.message.reply_text(
        welcome_msg,
        reply_markup=get_main_keyboard(),
        parse_mode='Markdown'
    )

async def check_subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج زر التحقق من الاشتراك"""
    query = update.callback_query
    user_id = query.from_user.id

    await query.answer()

    is_subscribed = await check_subscription(user_id, context)

    if is_subscribed:
        subscribers.add(user_id)
        await query.edit_message_text(
            f"""
✅ *تم التحقق بنجاح!* ✅

🎉 أهلًا بك في عائلتنا! 

{WELCOME_MESSAGE}

🚀 *استخدم الأزرار أدناه:*
            """,
            reply_markup=get_main_keyboard(),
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

async def morning_azkar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار الصباح"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        MORNING_AZKAR,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def evening_azkar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار المساء"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        EVENING_AZKAR,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def daily_quote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """اقتباس يومي"""
    query = update.callback_query
    await query.answer()

    quotes = [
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
        """
    ]

    import random
    quote = random.choice(quotes)

    await query.message.reply_text(
        quote,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )

async def latest_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        reply_markup=get_main_keyboard()
    )

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """الإعدادات"""
    query = update.callback_query
    await query.answer()

    keyboard = [
        [InlineKeyboardButton("🔔 تفعيل التذكيرات", callback_data='enable_notif')],
        [InlineKeyboardButton("🔕 إلغاء التذكيرات", callback_data='disable_notif')],
        [InlineKeyboardButton("⬅️ رجوع", callback_data='back')]
    ]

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
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """العودة للقائمة الرئيسية"""
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        """
🏠 *القائمة الرئيسية* 🏠

🚀 *اختر ما تحتاجه:*
        """,
        reply_markup=get_main_keyboard(),
        parse_mode='Markdown'
    )

# ═══════════════════════════════════════════════════════════════
# المهام المجدولة (التذكيرات الآلية)
# ═══════════════════════════════════════════════════════════════

async def send_morning_azkar(context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار الصباح للجميع"""
    for user_id in subscribers:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=MORNING_AZKAR,
                parse_mode='Markdown'
            )
            # رسالة فرحة إضافية
            await context.bot.send_message(
                chat_id=user_id,
                text="""
🌟 *صباح التفاؤل والأمل!* 🌟

💪 ابدأ يومك بذكر الله، وسترى العجب في حياتك!

🎯 *هل زرت قناتنا اليوم؟* 
📢 {CHANNEL_LINK}

✨ *يومك سعيد بإذن الله* ✨
                """,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error sending morning azkar to {user_id}: {e}")

async def send_evening_azkar(context: ContextTypes.DEFAULT_TYPE):
    """إرسال أذكار المساء للجميع"""
    for user_id in subscribers:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=EVENING_AZKAR,
                parse_mode='Markdown'
            )
            # رسالة فرحة إضافية
            await context.bot.send_message(
                chat_id=user_id,
                text="""
🌙 *مساء الهدوء والسكينة!* 🌙

🤲 اختم يومك بذكر الله، وانمَ مطمئناً

🎯 *تذكر:* كل لحظة تقربك من الله هي استثمار في آخرتك

📢 {CHANNEL_LINK}

✨ *ليلة سعيدة* ✨
                """,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error sending evening azkar to {user_id}: {e}")

async def new_post_notification(context: ContextTypes.DEFAULT_TYPE):
    """إشعار المنشور الجديد"""
    message = """
🎉 *خبر سار!* 🎉

📢 *تم نشر منشور جديد في قناتنا!*

✨ محتوى راقٍ ينتظرك:
• 💡 معلومات قيّمة
• 🧠 أفكار ملهمة  
• 📚 نصائح تطوير الذات

🔗 {CHANNEL_LINK}

🚀 *ادخل الآن واستفد!*
    """

    for user_id in subscribers:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error sending notification to {user_id}: {e}")

# ═══════════════════════════════════════════════════════════════
# أوامر إضافية للمشرف
# ═══════════════════════════════════════════════════════════════

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إرسال رسالة للجميع (للمشرف فقط)"""
    user_id = update.effective_user.id

    # هنا يجب وضع ID المشرف
    ADMIN_ID = 123456789  # ضع IDك هنا

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔️ هذا الأمر للمشرف فقط!")
        return

    if not context.args:
        await update.message.reply_text("📝 استخدم: /broadcast رسالتك")
        return

    message = ' '.join(context.args)
    count = 0

    for sub_id in subscribers:
        try:
            await context.bot.send_message(chat_id=sub_id, text=message, parse_mode='Markdown')
            count += 1
        except:
            pass

    await update.message.reply_text(f"✅ تم الإرسال لـ {count} مشترك")

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إحصائيات البوت"""
    await update.message.reply_text(
        f"""
📊 *إحصائيات البوت* 📊

👥 عدد المشتركين: *{len(subscribers)}*
📅 التاريخ: {datetime.now().strftime('%Y-%m-%d')}
⏰ الوقت: {datetime.now().strftime('%H:%M')}

✨ *البوت يعمل بنجاح!* ✨
        """,
        parse_mode='Markdown'
    )

# ═══════════════════════════════════════════════════════════════
# الدالة الرئيسية
# ═══════════════════════════════════════════════════════════════

def main():
    """تشغيل البوت"""
    application = Application.builder().token(BOT_TOKEN).build()

    # إضافة المعالجات
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("broadcast", broadcast))

    # معالجات الأزرار
    application.add_handler(CallbackQueryHandler(check_subscription_callback, pattern='^check_sub$'))
    application.add_handler(CallbackQueryHandler(morning_azkar, pattern='^morning$'))
    application.add_handler(CallbackQueryHandler(evening_azkar, pattern='^evening$'))
    application.add_handler(CallbackQueryHandler(daily_quote, pattern='^quote$'))
    application.add_handler(CallbackQueryHandler(latest_posts, pattern='^latest$'))
    application.add_handler(CallbackQueryHandler(settings, pattern='^settings$'))
    application.add_handler(CallbackQueryHandler(back_to_main, pattern='^back$'))

    # إعداد التذكيرات (توقيت مكة المكرمة)
    job_queue = application.job_queue

    # أذكار الصباح - الساعة 6:00 صباحاً
    job_queue.run_daily(
        send_morning_azkar,
        time=time(hour=6, minute=0, tzinfo=pytz.timezone('Asia/Riyadh'))
    )

    # أذكار المساء - الساعة 6:00 مساءً
    job_queue.run_daily(
        send_evening_azkar,
        time=time(hour=18, minute=0, tzinfo=pytz.timezone('Asia/Riyadh'))
    )

    print("🤖 Bot is running...")
    print("✨ Bot started successfully!")

    application.run_polling()

if __name__ == "__main__":
    main()