import telebot
from telebot import types
import os
import threading
import sqlite3
import time

# ضع الـ Token الجديد هنا
API_TOKEN ='8637304590:AAGBMvbCVkx4bmFaVUk1AHkr31iBCdyM-eo'
bot = telebot.TeleBot(API_TOKEN)
import os
import sqlite3
print("🔄 جاري تحديث بيانات العقارات في القناة...")
os.system("python main.py")
print("✅ تم تحديث القناة بنجاح.")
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

# 2. إنشاء قاعدة بيانات العملاء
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

init_leads_db()

# 3. دالة تشغيل الرادار (main.py) في الخلفية بشكل متكرر
def run_radar_loop():
    while True:
        try:
            print("🔄 الرادار يبدأ الآن في فحص العقارات الجديدة...")
            # تشغيل ملف main.py (تأكد من حذف الـ While True من داخل main.py)
            os.system("python main.py")
            print("💤 انتهى الفحص. الرادار في وضع الاستعداد لمدة 15 دقيقة...")
            time.sleep(900) # الانتظار 15 دقيقة
        except Exception as e:
            print(f"⚠️ خطأ في الرادار: {e}")
            time.sleep(60)

# تشغيل مسار الرادار بشكل مستقل لكي لا يعطل ردود البوت
radar_thread = threading.Thread(target=run_radar_loop)
radar_thread.daemon = True
radar_thread.start()

# 4. أوامر البوت التفاعلية
@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.InlineKeyboardMarkup()
    # رابط منصة Streamlit الخاصة بك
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
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    button = types.KeyboardButton("📱 مشاركة رقم جوالي للمعاينة", request_contact=True)
    markup.add(button)
    bot.send_message(call.message.chat.id, "فضلاً اضغط على الزر لمشاركة رقمك وسنتصل بك فوراً:", reply_markup=markup)

@bot.message_handler(content_types=['contact'])
def save_contact(message):
    if message.contact is not None:
        phone = message.contact.phone_number
        name = message.contact.first_name
        user_id = message.from_user.id

        try:
            conn = sqlite3.connect('leads.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO leads (name, phone, user_id) VALUES (?, ?, ?)',
                           (name, phone, user_id))
            conn.commit()
            conn.close()

            bot.send_message(message.chat.id,
                             f"✅ شكرًا لك يا {name}! تم استلام طلبك بنجاح، وسيتواصل معك مستشارنا العقاري قريبًا.")
            print(f"🔥 تم حفظ عميل جديد: {name} - {phone}")
        except Exception as e:
            print(f"❌ فشل حفظ العميل: {e}")

# 5. تشغيل البوت للاستجابة المستمرة
print("✅ البوت يعمل الآن ومستعد للرد على الرسائل 24/7...")
bot.polling(none_stop=True)
