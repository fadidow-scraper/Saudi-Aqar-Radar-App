import telebot
from telebot import types

# ضع الـ Token الجديد هنا
API_TOKEN = '8637304590:AAGBMvbCVkx4bmFaVUk1AHkr31iBCdyM-eo'
bot = telebot.TeleBot(API_TOKEN)

import sqlite3

# إنشاء قاعدة بيانات العملاء وتجهيز الجدول
def init_leads_db():
    conn = sqlite3.connect('leads.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT,
            user_id INTEGER,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# تشغيل الدالة لإنشاء الملف فوراً
init_leads_db()

@bot.message_handler(commands=['start'])
def send_welcome(message):
    # إنشاء أزرار تفاعلية
    markup = types.InlineKeyboardMarkup()

    # استبدل هذا الرابط برابط صفحة Streamlit لاحقاً
    web_app_url = "https://saudi-aappr-radar-app-379etghrcud8caguvdepia.streamlit.app/"

    btn_platform = types.InlineKeyboardButton(text="🌐 فتح المنصة الذكية", web_app=types.WebAppInfo(url=web_app_url))

    btn_request = types.InlineKeyboardButton("📞 طلب تواصل من مستشار", callback_data="contact_me")

    markup.add(btn_platform)
    markup.add(btn_request)

    bot.send_message(message.chat.id,
                     f"🏠 أهلاً بك {message.from_user.first_name} في رادار العقار السعودي.\n\n"
                     "أنا مساعدك الذكي للعثور على أفضل الفرص العقارية.\n"
                     "اضغط على الزر أدناه لتصفح المنصة بالصور والتحليلات.",
                     reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "contact_me")
def get_phone(call):
    # طلب رقم الجوال (صيد البيانات)
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    button = types.KeyboardButton("📱 مشاركة رقم جوالي للمعاينة", request_contact=True)
    markup.add(button)
    bot.send_message(call.message.chat.id, "فضلاً اضغط على الزر لمشاركة رقمك وسنتصل بك فوراً:", reply_markup=markup)


@bot.message_handler(content_types=['contact'])
def save_contact(message):
    if message.contact is not None:
        phone = message.contact.phone_number
        name = message.contact.first_name
        user_id = message.from_user.id  # أخذ معرف المستخدم

        # --- الخطوة الناقصة: الحفظ الفعلي في قاعدة البيانات ---
        conn = sqlite3.connect('leads.db')
        cursor = conn.cursor()
        cursor.execute('INSERT INTO leads (name, phone, user_id) VALUES (?, ?, ?)',
                       (name, phone, user_id))
        conn.commit()  # تثبيت الحفظ
        conn.close()
        # --------------------------------------------------

        # الرد على العميل
        bot.send_message(message.chat.id,
                         f"✅ شكرًا لك يا {name}! تم استلام طلبك بنجاح، وسيتواصل معك مستشارنا العقاري قريبًا.")

        # تنبيه في الـ Terminal
        print(f"🔥 تم حفظ عميل جديد في القاعدة: {name} - رقم الهاتف: {phone}")


# هذه الدالة هي المسؤولة عن استقبال رقم الهاتف بعد ضغط المستخدم على الزر
@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    if message.contact is not None:
        phone = message.contact.phone_number
        name = message.contact.first_name

        # 1. إرسال تأكيد للعميل في التلجرام
        bot.send_message(message.chat.id,
                         f"✅ شكراً لك يا {name}، تم استلام رقمك بنجاح ({phone}). سيتواصل معك مستشارنا العقاري قريباً.")

        # 2. إظهار الرقم في الـ Terminal عندك (مصدر الأرباح)
        print("" + "=" * 30)
        print(f"🔥 عميل جديد مهتم!")
        print(f"👤 الاسم: {name}")
        print(f"📞 الهاتف: {phone}")
        print("" + "=" * 30)


bot.polling()
