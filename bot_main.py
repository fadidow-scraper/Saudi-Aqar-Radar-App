import telebot
from telebot import types
import os
import sqlite3
import threading
import time

# 1. جلب التوكن من إعدادات Render
API_TOKEN = os.getenv("API_TOKEN")

# 2. تعريف البوت (تأكد أن هذا السطر موجود قبل سطر الحذف)
bot = telebot.TeleBot(API_TOKEN)

# 3. 🔥 السطر السحري لطرد أي نسخة أخرى معلقة
bot.delete_webhook(drop_pending_updates=True)


# 2. إنشاء قاعدة بيانات العملاء (محلية مؤقتاً)
def init_leads_db():
    try:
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
    except Exception as e:
        print(f"❌ خطأ قاعدة بيانات العملاء: {e}")

init_leads_db()

# 3. دالة تشغيل الرادار (main.py) في الخلفية
def run_radar_loop():
    # ننتظر قليلاً قبل أول دورة لضمان استقرار السيرفر
    time.sleep(10)
    while True:
        try:
            print("🔄 الرادار يبدأ الآن في فحص العقارات الجديدة...")
            # تشغيل الملف الرئيسي الذي يسحب البيانات
            os.system("python main.py")
            print("💤 انتهى الفحص. الرادار في وضع الاستعداد لمدة 15 دقيقة...")
            time.sleep(900) # فحص كل ربع ساعة
        except Exception as e:
            print(f"⚠️ خطأ في دورة الرادار: {e}")
            time.sleep(60)

# تشغيل الرادار في مسار منفصل (Thread) لكي لا يعطل ردود البوت
radar_thread = threading.Thread(target=run_radar_loop)
radar_thread.daemon = True
radar_thread.start()

# 4. أوامر البوت التفاعلية
@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        markup = types.InlineKeyboardMarkup()
        # رابط منصة Render الخاصة بك (يجب تغييره لرابط موقعك الحقيقي)
        web_app_url = os.getenv("https://saudi-aqar-radar-app.onrender.com")

        btn_platform = types.InlineKeyboardButton(text="🌐 فتح المنصة الذكية", web_app=types.WebAppInfo(url=web_app_url))
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل من مستشار", callback_data="contact_me")

        markup.add(btn_platform)
        markup.add(btn_request)

        bot.send_message(message.chat.id,
                         f"🏠 أهلاً بك {message.from_user.first_name} في رادار العقار السعودي.\n\n"
                         "أنا مساعدك الذكي للعثور على أفضل الفرص العقارية.\n"
                         "اضغط على الزر أدناه لتصفح المنصة بالصور والتحليلات.",
                         reply_markup=markup)
    except Exception as e:
        print(f"❌ خطأ في تنفيذ أمر START: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "contact_me")
def get_phone(call):
    try:
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        button = types.KeyboardButton("📱 مشاركة رقم جوالي للمعاينة", request_contact=True)
        markup.add(button)
        bot.send_message(call.message.chat.id, "فضلاً اضغط على الزر أدناه لمشاركة رقمك وسنتصل بك فوراً:", reply_markup=markup)
    except Exception as e:
        print(f"❌ خطأ في طلب الهاتف: {e}")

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
            print(f"❌ فشل حفظ العميل في DB: {e}")

# 5. تشغيل البوت
if __name__ == "__main__":
    print("✅ البوت مستعد للرد الآن 24/7...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)


