import telebot
from telebot import types
import os
import sqlite3
import threading
import time
from main import start_scraping # استدعاء الدالة مباشرة لضمان الاستقرار

# 1. إعداد البوت
API_TOKEN = os.getenv("API_TOKEN")
bot = telebot.TeleBot(API_TOKEN)

# 🔥 السطر السحري: حذف أي اتصال قديم وتنظيف الرسائل المعلقة
try:
    bot.delete_webhook(drop_pending_updates=True)
except Exception as e:
    print(f"⚠️ تنبيه أثناء حذف الـ Webhook: {e}")

# 2. إنشاء قاعدة بيانات العملاء
def init_leads_db():
    try:
        conn = sqlite3.connect('leads.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT, phone TEXT, user_id INTEGER,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"❌ خطأ قاعدة بيانات العملاء: {e}")

init_leads_db()

# 3. دالة تشغيل الرادار في الخلفية
def run_radar_loop():
    time.sleep(15) # انتظار استقرار السيرفر
    while True:
        try:
            print("🔄 الرادار يبدأ الآن في فحص العقارات الجديدة...")
            start_scraping() # استدعاء الدالة مباشرة
            print("💤 انتهى الفحص. استراحة لمدة 15 دقيقة...")
            time.sleep(900) 
        except Exception as e:
            print(f"⚠️ خطأ في دورة الرادار: {e}")
            time.sleep(60)

# تشغيل الرادار في Thread منفصل
radar_thread = threading.Thread(target=run_radar_loop)
radar_thread.daemon = True
radar_thread.start()

# 4. أوامر البوت
@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        markup = types.InlineKeyboardMarkup()
        web_app_url = "https://saudi-aqar-radar-app.onrender.com"

        btn_platform = types.InlineKeyboardButton(text="🌐 فتح المنصة الذكية", web_app=types.WebAppInfo(url=web_app_url))
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل من مستشار", callback_data="contact_me")

        markup.add(btn_platform)
        markup.add(btn_request)

        bot.send_message(message.chat.id,
                         f"🏠 أهلاً بك {message.from_user.first_name} في رادار العقار السعودي.\n\n"
                         "أنا مساعدك الذكي للعثور على أفضل الفرص العقارية.",
                         reply_markup=markup)
    except Exception as e:
        print(f"❌ خطأ في START: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "contact_me")
def get_phone(call):
    try:
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        button = types.KeyboardButton("📱 مشاركة رقم جوالي للمعاينة", request_contact=True)
        markup.add(button)
        bot.send_message(call.message.chat.id, "فضلاً اضغط على الزر أدناه لمشاركة رقمك:", reply_markup=markup)
    except Exception as e:
        print(f"❌ خطأ في طلب الهاتف: {e}")

@bot.message_handler(content_types=['contact'])
def save_contact(message):
    if message.contact:
        try:
            conn = sqlite3.connect('leads.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO leads (name, phone, user_id) VALUES (?, ?, ?)',
                           (message.contact.first_name, message.contact.phone_number, message.from_user.id))
            conn.commit()
            conn.close()
            bot.send_message(message.chat.id, "✅ شكرًا لك! سيتم التواصل معك قريبًا.")
        except Exception as e:
            print(f"❌ فشل حفظ العميل: {e}")

# 5. التشغيل النهائي (تم حذف التكرار وتصحيح المسافات)
if __name__ == "__main__":
    print("✅ البوت والرادار يعملان الآن بنجاح...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)


    bot.infinity_polling(timeout=60, long_polling_timeout=60)


