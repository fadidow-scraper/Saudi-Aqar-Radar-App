import telebot
from telebot import types
import os
import sqlite3
import threading
import time
from flask import Flask # إضافة Flask
from main import start_scraping

# 1. إعداد خادم الويب لمنع Render من إغلاق البوت
app = Flask(__name__)

@app.route('/')
def health_check():
    return "Bot is Running!", 200

def run_flask():
    # Render يطلب تشغيل السيرفر على بورت 10000 أو المتغير المسمى PORT
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# 2. إعداد البوت
API_TOKEN = os.getenv("API_TOKEN")
bot = telebot.TeleBot(API_TOKEN)

# تنظيف الاتصالات القديمة
try:
    bot.delete_webhook(drop_pending_updates=True)
except Exception as e:
    print(f"⚠️ Webhook Clean: {e}")

# 3. قاعدة بيانات العملاء (تنبيه: ستفقد البيانات عند إعادة تشغيل Render إلا إذا استخدمت Neon)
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

# 4. الرادار في الخلفية
def run_radar_loop():
    time.sleep(20) # تأخير بسيط لبدء التشغيل
    while True:
        try:
            print("🔄 الرادار يبدأ الآن مسح السوق...")
            start_scraping()
            print("💤 استراحة لمدة 15 دقيقة لتجنب الحظر...")
            time.sleep(900) 
        except Exception as e:
            print(f"⚠️ Radar Error: {e}")
            time.sleep(60)

# 5. أوامر البوت
@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        markup = types.InlineKeyboardMarkup()
        # تأكد من تحديث هذا الرابط برابط تطبيق Streamlit الخاص بك
        web_app_url = "https://saudi-aqar-radar-app.onrender.com/"
        btn_platform = types.InlineKeyboardButton(text="🌐 فتح المنصة الذكية", web_app=types.WebAppInfo(url=web_app_url))
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل", callback_data="contact_me")
        markup.add(btn_platform)
        markup.add(btn_request)
        bot.send_message(message.chat.id, f"🏠 أهلاً بك {message.from_user.first_name} في رادار العقار السعودي.\nنحن نبحث لك عن أفضل الفرص الآن.", reply_markup=markup)
    except Exception as e:
        print(f"❌ Start Error: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "contact_me")
def get_phone(call):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    button = types.KeyboardButton("📱 مشاركة رقم الجوال", request_contact=True)
    markup.add(button)
    bot.send_message(call.message.chat.id, "فضلاً اضغط على الزر بالأسفل لمشاركة رقمك مع قسم المبيعات:", reply_markup=markup)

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
            bot.send_message(message.chat.id, "✅ تم استلام طلبك بنجاح، سيتواصل معك أحد مستشارينا قريباً.")
        except Exception as e:
            print(f"❌ Save Error: {e}")

# 6. التشغيل النهائي المشترك
if __name__ == "__main__":
    # تشغيل سيرفر Flask في خيط منفصل
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    # تشغيل الرادار في خيط منفصل
    radar_thread = threading.Thread(target=run_radar_loop)
    radar_thread.daemon = True
    radar_thread.start()

    print("✅ البوت والسيرفر والرادار يعملون الآن...")
    bot.infinity_polling(timeout=60)




