import telebot
from telebot import types
import os
import sqlite3
import threading
import time
from main import start_scraping

# 1. إعداد البوت
API_TOKEN = os.getenv("API_TOKEN")
bot = telebot.TeleBot(API_TOKEN)

# تنظيف الاتصالات القديمة
try:
    bot.delete_webhook(drop_pending_updates=True)
except Exception as e:
    print(f"⚠️ Webhook Clean: {e}")

# 2. قاعدة بيانات العملاء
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
        print(f"❌ DB Error: {e}")

init_leads_db()

# 3. الرادار في الخلفية
def run_radar_loop():
    time.sleep(15)
    while True:
        try:
            print("🔄 الرادار يبدأ الآن...")
            start_scraping()
            print("💤 استراحة لمدة 15 دقيقة...")
            time.sleep(900) 
        except Exception as e:
            print(f"⚠️ Radar Error: {e}")
            time.sleep(60)

radar_thread = threading.Thread(target=run_radar_loop)
radar_thread.daemon = True
radar_thread.start()

# 4. أوامر البوت
@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        markup = types.InlineKeyboardMarkup()
        web_app_url = "https://saudi-aqar-radar-app.onrender.com/"
        btn_platform = types.InlineKeyboardButton(text="🌐 فتح المنصة الذكية", web_app=types.WebAppInfo(url=web_app_url))
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل", callback_data="contact_me")
        markup.add(btn_platform)
        markup.add(btn_request)
        bot.send_message(message.chat.id, f"🏠 أهلاً بك {message.from_user.first_name} في رادار العقار السعودي.", reply_markup=markup)
    except Exception as e:
        print(f"❌ Start Error: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "contact_me")
def get_phone(call):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    button = types.KeyboardButton("📱 مشاركة رقم الجوال", request_contact=True)
    markup.add(button)
    bot.send_message(call.message.chat.id, "فضلاً شارك رقمك للمعاينة:", reply_markup=markup)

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
            bot.send_message(message.chat.id, "✅ تم استلام طلبك.")
        except Exception as e:
            print(f"❌ Save Error: {e}")

# 5. التشغيل النهائي (تأكد من عدم وجود أي مسافة قبل كلمة if)
if __name__ == "__main__":
    print("✅ البوت يعمل الآن...")
    bot.infinity_polling(timeout=60)



