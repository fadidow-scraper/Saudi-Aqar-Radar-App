import telebot
from telebot import types
import sqlite3
import threading
import time
import os
from main import start_scraping
from config import api
from config import OpenRouter_api
from config import FREE_LIMIT
import requests
import json


API_TOKEN = api
bot = telebot.TeleBot(API_TOKEN)
openrouter_key = OpenRouter_api

import cloudscraper  # تأكد من وجود هذا الاستيراد في أعلى الملف
import json


def ask_ai_about_real_estate(user_query, user_id):
    try:
        # 1. التحقق من حالة المستخدم (VIP أم عادي) لضمان التميز في الرد
        is_vip_status = is_user_vip(user_id)

        # 1. استخراج اسم الحي من سؤال المستخدم (ذكاء اصطناعي محلي بسيط)
        import re
        # نبحث عن أي كلمة تأتي بعد كلمة "حي" أو أي كلمة تبدو كاسم حي
        district_match = re.search(r'حي\s+([^\s،,]+)', user_query)
        district_name = district_match.group(1) if district_match else None

        conn = sqlite3.connect('real_estate.db')
        cursor = conn.cursor()

        # 2. بناء الاستعلام بناءً على وجود حي في السؤال أو عدمه
        if district_name:
            # إذا ذكر المستخدم حياً معيناً، نركز البحث عليه حصراً (آخر 100 عقار بالحي)
            if is_vip_status:
                query = "SELECT property_type, area, price, location FROM saudi_properties WHERE location LIKE ? ORDER BY id DESC LIMIT 100"
            else:
                query = "SELECT property_type, area, price, location FROM saudi_properties WHERE is_vip = 0 AND location LIKE ? ORDER BY id DESC LIMIT 100"

            cursor.execute(query, (f"%{district_name}%",))
        else:
            # إذا لم يذكر حياً، نجلب آخر 100 عقار عامة كما كان في كودك القديم
            if is_vip_status:
                query = "SELECT property_type, area, price, location FROM saudi_properties ORDER BY id DESC LIMIT 100"
            else:
                query = "SELECT property_type, area, price, location FROM saudi_properties WHERE is_vip = 0 ORDER BY id DESC LIMIT 100"

            cursor.execute(query)

        recent_listings = cursor.fetchall()

        # جلب عدد صفقات VIP الحقيقية لاستخدامها في "تطماع" المستخدم العادي
        cursor.execute("SELECT COUNT(*) FROM saudi_properties WHERE is_vip = 1")
        vip_count_result = cursor.fetchone()
        vip_deals_count = vip_count_result[0] if vip_count_result else 0
        conn.close()

        # 3. بناء تعليمات النظام (System Instructions) - المحرك الذكي للبوت
        if is_vip_status:
            # --- سياق الـ VIP: تقرير استثماري مقتضب وحاد ---
            system_instruction = (
                "أنت الآن 'رادار العقار الذكي - نسخة VIP الحصرية'. العميل أمامك مستثمر متميز. "
                "يجب أن يكون ردك قوياً، مقتضباً، ومركزاً على الأرقام الاستثمارية فقط. "
                "حلل العقار المطلوب حصراً وقارنه ببيانات السوق التي سأزودك بها. "
                "يجب أن يتضمن ردك: الجدوى الاستثمارية، تحليل سعر المتر مقابل الحي، والوفر المالي المحقق بالريال. "
                "❌ تحذير صارم: لا تتحدث عن أي مدن أو أحياء أخرى غير التي سأل عنها العميل. ركز فقط على طلبه."
            )
        else:
            # --- سياق العادي: تحليل تشويقي + استراتيجية المبيعات ---
            system_instruction = (
                "أنت خبير عقاري سعودي ذكي. أنت تعرض الآن البيانات العامة فقط للمستخدم. "
                f"ملاحظة سرية: لدينا حالياً {vip_deals_count} صفقات لقطات (VIP) مخفية عن هذا المستخدم في هذا الحي. "
                "في ردك، حلل طلبه بذكاء وادمج أسلوباً تسويقياً جذاباً يوحي بأنك كخبير 'ترى' فرصاً استثمارية "
                "بأسعار خيالية وخصومات تصل لـ 15% في هذا الحي لا يراها هو، وحفزه بقوة للترقية لرؤية التفاصيل."
            )

        # 4. تجميع بيانات السوق الحالية لتزويد الذكاء الاصطناعي بمرجع للمقارنة
        market_context = "\nإليك آخر العقارات المرصودة في السوق حالياً للمقارنة والتحليل:\n"
        for item in recent_listings:
            market_context += f"- {item[0]} بمساحة {item[1]}م، بسعر {item[2]} ريال، في {item[3]}\n"

        # 5. إرسال الطلب إلى المحلل الذكي (OpenRouter / Gemini)
        scraper = cloudscraper.create_scraper()
        headers = {
            "Authorization": f"Bearer {openrouter_key.strip()}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://saudi-aqar-radar.com",
            "X-Title": "Aqar Radar Bot"
        }

        payload = {
            "model": "google/gemini-2.0-flash-lite-001",
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": f"{market_context}\n\nسؤال العميل الآن: {user_query}"}
            ],
            "temperature": 0.3  # درجة حرارة منخفضة جداً لضمان الدقة ومنع الهذيان بمدن أخرى ✅
        }

        response = scraper.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
            timeout=60
        )

        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            return "⚠️ المحلل الذكي مشغول بتحديث بيانات السوق، يرجى المحاولة بعد قليل."

    except Exception as e:
        print(f"❌ AI Logic Error: {e}")
        return "عذراً، واجهت مشكلة في معالجة البيانات العقارية حالياً."


# 2. قاعدة بيانات العملاء (تخزين المهتمين بالمعاينة)
def init_leads_db():
    try:
        conn = sqlite3.connect('leads.db')
        cursor = conn.cursor()
        # إنشاء الجدول بالهيكلية الجديدة
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT, 
                phone TEXT, 
                user_id INTEGER UNIQUE,
                is_vip INTEGER DEFAULT 0,
                free_queries INTEGER DEFAULT 3,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # كود احتياطي: إضافة الأعمدة في حال كان الجدول موجوداً مسبقاً ولم تظهر فيه
        try:
            cursor.execute("ALTER TABLE leads ADD COLUMN is_vip INTEGER DEFAULT 0")
            cursor.execute("ALTER TABLE leads ADD COLUMN free_queries INTEGER DEFAULT 2")
        except:
            pass  # الأعمدة موجودة مسبقاً

        conn.commit()
        conn.close()
    except Exception as e:
        print(f"❌ خطأ في قاعدة بيانات العملاء: {e}")


init_leads_db()


def is_user_vip(user_id):
    # هنا يمكنك الربط مع جدول المشتركين إذا كان لديك
    # كحل سريع حالياً: يمكنك إضافة الـ IDs يدوياً أو برمجياً عند التفعيل
    try:
        conn = sqlite3.connect('leads.db')
        cursor = conn.cursor()
        # نفترض أن جدول leads فيه عمود اسمه is_vip (0 أو 1)
        cursor.execute("SELECT is_vip FROM leads WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result and result[0] == 1
    except:
        return False

# 3. محرك الرادار (يعمل في الخلفية لسحب البيانات)
def run_radar_loop():
    print("⏳ الرادار سينتظر استقرار البوت (30 ثانية)...")
    time.sleep(30)
    while True:
        try:
            print("\n🔄 [رادار العقار] جاري مسح السوق الآن...")
            start_scraping()
            print("💤 استراحة لمدة 5 دقيقة...")
            time.sleep(1800)
        except Exception as e:
            print(f"⚠️ خطأ في الرادار: {e}")
            time.sleep(60)


# 1. تعريف الهوية (فادي: ضع الآيدي الخاص بك هنا ليعرف البوت أنك المدير)
ADMIN_ID = 1099426704  # تأكد من وضع رقمك الصحيح من @userinfobot


@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name

    full_text = message.text if message.text else ""
    is_vip_user = is_user_vip(user_id)

    # 1. حالة طلب المعاينة (قادم من القناة الخاصة) 🧐
    if "inspect_" in full_text:

        try:
            prop_info = full_text.split("inspect_")[-1].replace("_", " ")
        except:
            prop_info = "عقار مختار"

        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        markup.add(types.KeyboardButton("📱 مشاركة رقم الجوال لتأكيد المعاينة", request_contact=True))

        bot.send_message(message.chat.id, f"👑 **قسم الـ VIP**\n\nلقد أبديت اهتمامك بـ: `{prop_info}`",
                         parse_mode='Markdown')
        bot.send_message(message.chat.id, "📍 اضغط بالأسفل لمشاركة رقمك وتنسيق الزيارة 👇", reply_markup=markup)
        return

    # 2. حالة طلب الشراء (قادم من القناة العامة) 💸
    elif "buy" in full_text:

        if is_vip_user:
            bot.send_message(message.chat.id, "✨ حسابك مفعل بالفعل في باقة VIP. استمتع بميزاتك!")
            return

        my_usdt_address = "TJKSg6siDrMj5gtik7ft3T6VjmZaX6udfD"
        payment_msg = (
            "🚀 **باقات الاستثمار في راصد العقار VIP** 💎\n\n"
            "انضم الآن واحصل على لقطات توفر لك مئات الآلاف مع تحليل دقيق للربح.\n\n"
            "🎯 **الباقات المتوفرة:**\n"
            "🎯 **الباقات الاستثمارية:**\n"
            "☀️ **يومي:** 2 USDT (تجربة)\n"
            "📅 **أسبوعي:** 9 USDT\n"
            "🌙 **شهري:** 30 USDT 🔥 (خصم خاص)\n"
            "🏆 **3 شهور:** 75 USDT\n"
            "💎 **سنوي:** 230 USDT\n\n"
            "🤖 **باقة المحلل فقط:** 1 USDT شهرياً\n\n"
            
            "🌐 **الشبكة:** TRC20 (Tron)\n"
            "📍 **عنوان المحفظة (اضغط للنسخ):**\n"
            f"`{my_usdt_address}`\n\n"
            "✅ بعد التحويل، يرجى **إرسال صورة الإيصال هنا في البوت**.\n"
            "⏳ جاري التحقق من بلوكتشين فور إرسال الصورة وتفعيل حسابك آلياً."
        )

        bot.send_message(message.chat.id, payment_msg, parse_mode='Markdown')
        return

    # 3. رسالة الترحيب العادية (تختلف حسب المشترك) 🏠
    markup = types.InlineKeyboardMarkup(row_width=1)

    if is_vip_user:
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل لمعاينة عقار", callback_data="contact_me")

        markup.add(btn_request )
        msg = f"🏠 أهلاً بك {user_name} (عضو VIP) 👑\n\nأنت الآن تستخدم النسخة الكاملة من الرادار."
    else:
        btn_vip = types.InlineKeyboardButton("💎 تفعيل باقة اللقطات VIP", callback_data="buy_vip")
        btn_request = types.InlineKeyboardButton("📞 طلب تواصل لمعاينة", callback_data="contact_me")

        markup.add(btn_vip, btn_request)
        msg = (
            f"🏠 أهلاً بك {user_name} في رادار العقار.\n\n"
            f"اشترك الآن للوصول للقطات الحصرية.\n"
            f"💡 يمكنك مراسلة البوت وتحليل العقارات، لكن لديك {FREE_LIMIT} محاولات مجانية فقط."
        )
    bot.send_message(message.chat.id, msg, reply_markup=markup)


@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    # --- حالة طلب اشتراك VIP ---
    if call.data == "buy_vip":
        bot.answer_callback_query(call.id)
        my_usdt_address = "TJKSg6siDrMj5gtik7ft3T6VjmZaX6udfD"

        payment_msg = (
            "🚀 **باقات الاستثمار في راصد العقار VIP** 💎\n\n"
            "انضم الآن واحصل على لقطات توفر لك مئات الآلاف مع تحليل دقيق للربح.\n\n"
            "🎯 **الباقات المتوفرة:**\n"
            "🎯 **الباقات الاستثمارية:**\n"
            "☀️ **يومي:** 2 USDT (تجربة)\n"
            "📅 **أسبوعي:** 9 USDT\n"
            "🌙 **شهري:** 30 USDT 🔥 (خصم خاص)\n"
            "🏆 **3 شهور:** 75 USDT\n"
            "💎 **سنوي:** 230 USDT\n\n"
            "🤖 **باقة المحلل فقط:** 1 USDT شهرياً\n\n"

            "🌐 **الشبكة:** TRC20 (Tron)\n"
            "📍 **عنوان المحفظة (اضغط للنسخ):**\n"
            f"`{my_usdt_address}`\n\n"
            "✅ بعد التحويل، يرجى **إرسال صورة الإيصال هنا في البوت**.\n"
            "⏳ جاري التحقق من بلوكتشين فور إرسال الصورة وتفعيل حسابك آلياً."
        )

        markup = types.InlineKeyboardMarkup()
        btn_contact = types.InlineKeyboardButton("💬 تواصل مع المدير (استفسار)", url="https://t.me")
        markup.add(btn_contact)

        bot.send_message(call.message.chat.id, payment_msg, parse_mode='Markdown', reply_markup=markup)

    # --- حالة طلب معاينة عقار (المعدلة لجمع البيانات) ---
    elif call.data == "contact_me":
        bot.answer_callback_query(call.id)

        # إنشاء لوحة أزرار تطلب الرقم بشكل رسمي
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        button = types.KeyboardButton("📱 مشاركة رقم الجوال لتلقي التفاصيل والموقع", request_contact=True)
        markup.add(button)

        # رسالة ذكية تحفز المستخدم
        bot.send_message(
            call.message.chat.id,
            "📍 **تأكيد الاهتمام بالمعاينة**\n\n"
            "للحصول على الموقع الدقيق على Google Maps وتنسيق موعد مع المعلن، "
            "فضلاً اضغط على الزر بالأسفل لمشاركة رقم جوالك بنقرة واحدة 👇",
            reply_markup=markup,
            parse_mode='Markdown'
        )

    # --- لوحة تحكم المدير (تفعيل المشترك وتحديث حالته في القاعدة) ---
    elif call.data.startswith("approve_"):
        user_id = int(call.data.split("_")[1])
        try:
            # 🚀 خطوة جلب الاسم: نسأل تليجرام عن بيانات صاحب هذا الآيدي
            user_info = bot.get_chat(user_id)
            user_real_name = user_info.first_name if user_info.first_name else "مستخدم عقار"

            conn = sqlite3.connect('leads.db')
            cursor = conn.cursor()

            # 🛑 التأكد من وجود العميل في القاعدة أولاً
            cursor.execute("SELECT id FROM leads WHERE user_id = ?", (user_id,))
            if cursor.fetchone() is None:
                # إذا لم يكن موجوداً، نقوم بإنشائه فوراً مع حفظ "الاسم" ✅
                cursor.execute("INSERT INTO leads (user_id, name, is_vip, free_queries) VALUES (?, ?, 1, 9999)",
                               (user_id, user_real_name))
            else:
                # إذا كان موجوداً، نقوم بتحديث حالته واسمه أيضاً ✅
                cursor.execute("UPDATE leads SET is_vip = 1, free_queries = 9999, name = ? WHERE user_id = ?",
                               (user_real_name, user_id))

            conn.commit()
            conn.close()

            # ... أكمل باقي الكود الخاص برابط القناة كما هو ...

            TARGET_CHANNEL_ID = "-1003769785104"
            invite_link = bot.create_chat_invite_link(TARGET_CHANNEL_ID, member_limit=1).invite_link

            congrats_text = (
                f"🎉 **تهانينا! تم تفعيل اشتراك VIP بنجاح.**\n\n"
                f"لديك الآن وصول غير محدود للمحلل العقاري الذكي وقناة اللقطات الحصرية.\n\n"
                f"إليك رابط الدخول الخاص بك (صالح لمرة واحدة):\n"
                f"🔗 {invite_link}\n\n"
                f"استثماراً موفقاً! 📈"
            )
            bot.send_message(user_id, congrats_text, parse_mode='Markdown')

            bot.answer_callback_query(call.id, "✅ تم التفعيل بنجاح")
            bot.edit_message_caption(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                caption=f"🟢 **تم تفعيل المشترك بنجاح**\nالآيدي: `{user_id}`\nالحالة: VIP مُفعل"
            )

        except Exception as e:
            error_msg = f"❌ خطأ في التفعيل: {str(e)}"
            bot.answer_callback_query(call.id, error_msg)

    # --- لوحة تحكم المدير (شحن محاولات فقط - باقة 1$) ---
    # --- لوحة تحكم المدير (شحن 200 محاولة - باقة المحلل) ---
    elif call.data.startswith("refill_"):
        user_id = int(call.data.split("_")[1])
        try:
            # 🚀 جلب اسم العميل من تليجرام لإنهاء مشكلة الـ NULL
            user_info = bot.get_chat(user_id)
            user_real_name = user_info.first_name if user_info.first_name else "مستخدم عقار"

            conn = sqlite3.connect('leads.db')
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM leads WHERE user_id = ?", (user_id,))
            if cursor.fetchone() is None:
                # إنشاء سجل جديد مع الاسم ✅
                cursor.execute("INSERT INTO leads (user_id, name, is_vip, free_queries) VALUES (?, ?, 0, 200)",
                               (user_id, user_real_name))
            else:
                # تحديث الرصيد والاسم ✅
                cursor.execute("UPDATE leads SET free_queries = 200, name = ? WHERE user_id = ?",
                               (user_real_name, user_id))

            conn.commit()
            conn.close()

            # ... أكمل باقي الكود (إرسال رسالة تفعيل الباقة للمستخدم) كما هو ...

            refill_text = (
                "✅ **تم تفعيل باقة المحلل الذكي بنجاح!**\n\n"
                "لديك الآن **200 استشارة إضافية** للدردشة مع البوت وتحليل العقارات.\n"
                "🤖 يمكنك البدء بإرسال أسئلتك الآن!"
            )
            bot.send_message(user_id, refill_text, parse_mode='Markdown')

            bot.answer_callback_query(call.id, "✅ تم شحن 200 محاولة")
            bot.edit_message_caption(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                caption=f"🔵 **تم شحن رصيد المحلل فقط**\nالآيدي: `{user_id}`\nالرصيد: 200 محاولة"
            )
        except Exception as e:
            bot.answer_callback_query(call.id, f"❌ خطأ في الشحن: {str(e)}")


# 5. معالج استقبال الصور (إيصالات الدفع)
@bot.message_handler(content_types=['photo'])
def handle_payment_photo(message):
    # إذا كان المرسل هو مستخدم (وليس المدير)
    if message.chat.id != ADMIN_ID:
        # رد فوري للعميل (نص عام يشمل تفعيل الخدمة)
        bot.reply_to(message,
                     "✅ **تم استلام طلبك بنجاح**\n\n"
            "⏳ جاري التحقق من عملية الدفع...\n"
            "عادةً يتم التفعيل خلال 5 إلى 15 دقيقة\n\n"
            "🔔 سيتم إشعارك فور تفعيل اشتراكك\n\n"
            "شكراً لثقتك 🤝")

        # تحويل الصورة للمدير (أنت) مع خيارات التفعيل
        # row_width=1 تجعل الأزرار تظهر تحت بعضها بشكل مرتب
        markup = types.InlineKeyboardMarkup(row_width=1)

        # الخيار الأول: باقة الـ 40 دولار (VIP والقناة)
        btn_approve = types.InlineKeyboardButton("👑 تفعيل VIP وإرسال رابط القناة",
                                                 callback_data=f"approve_{message.from_user.id}")

        # الخيار الثاني: باقة الـ 1 دولار (شحن محاولات فقط)
        btn_refill = types.InlineKeyboardButton("🤖 شحن المحلل الذكي فقط (200 محاولة)",
                                                callback_data=f"refill_{message.from_user.id}")

        markup.add(btn_approve, btn_refill)

        # إرسال البيانات والتنبيه للمدير (أنت)
        bot.send_message(ADMIN_ID,
                         f"🔔 **وصل إيصال دفع جديد!**\nالاسم: {message.from_user.first_name}\nالآيدي: `{message.from_user.id}`")
        bot.send_photo(ADMIN_ID, message.photo[-1].file_id, reply_markup=markup)


@bot.message_handler(content_types=['contact'])
def save_contact(message):
    if message.contact:
        try:
            conn = sqlite3.connect('leads.db')
            cursor = conn.cursor()

            # تم ربط القيمة الافتراضية بـ FREE_LIMIT لضمان التوافق
            cursor.execute(f'''
                INSERT OR REPLACE INTO leads (user_id, name, phone, free_queries, is_vip)
                VALUES (?, ?, ?, 
                    COALESCE((SELECT free_queries FROM leads WHERE user_id = ?), {FREE_LIMIT}),
                    COALESCE((SELECT is_vip FROM leads WHERE user_id = ?), 0)
                )
            ''', (message.from_user.id, message.contact.first_name, message.contact.phone_number,
                  message.from_user.id, message.from_user.id))

            conn.commit()
            print(f"✅ تم حفظ العميل {message.from_user.id} في قاعدة البيانات.")  # أضف هذا السطر للفحص
            conn.close()

            markup = types.ReplyKeyboardRemove()
            bot.send_message(message.chat.id, "✅ تم حفظ بياناتك بنجاح سيتم التواصل معك في اقرب وقت .", reply_markup=markup)

        except Exception as e:
            print(f"❌ خطأ تقني في الحفظ: {e}")


# 6. معالج الأسئلة النصية (المحلل العقاري الذكي)
@bot.message_handler(func=lambda message: True)
def handle_chat(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name

    try:
        conn = sqlite3.connect('leads.db')
        cursor = conn.cursor()

        # استخدام المتغير العام FREE_LIMIT
        cursor.execute("INSERT OR IGNORE INTO leads (user_id, name, free_queries) VALUES (?, ?, ?)",
                       (user_id, user_name, FREE_LIMIT))
        conn.commit()

        cursor.execute("SELECT is_vip, free_queries FROM leads WHERE user_id = ?", (user_id,))
        user_data = cursor.fetchone()
        is_vip, free_queries = user_data[0], user_data[1]

        if is_vip == 1 or free_queries > 0:
            bot.send_chat_action(message.chat.id, 'typing')
            answer = ask_ai_about_real_estate(message.text, user_id)

            if is_vip == 1:
                final_reply = f"✨ **تحليل VIP الحصري:**\n\n{answer}"
                markup = None
            else:
                new_balance = free_queries - 1
                # تم تصحيح السطر أدناه (إزالة FREE_LIMIT الزائدة) ✅
                cursor.execute("UPDATE leads SET free_queries = ? WHERE user_id = ?", (new_balance, user_id))
                conn.commit()
                final_reply = f"✨ **تحليل الرادار الذكي (تجريبي):**\n\n{answer}\n\n⚠️ متبقي لك: `{new_balance}` استشارة مجانية."
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("💎 تفعيل الوصول غير المحدود VIP", callback_data="buy_vip"))

            try:
                bot.reply_to(message, final_reply, parse_mode='Markdown', reply_markup=markup)
            except Exception:
                bot.reply_to(message, final_reply, reply_markup=markup)

        else:
            my_usdt_address = "TJKSg6siDrMj5gtik7ft3T6VjmZaX6udfD"
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("💬 تواصل مع الإدارة", url="https://t.me"))

            # الرسالة البيعية المنسقة
            sales_msg = (
                f"⚠️ **عذراً {user_name}، انتهت محاولاتك المجانية!**\n\n"
                "انضم الآن واحصل على لقطات توفر لك مئات الآلاف مع تحليل دقيق للربح.\n\n"
            "🎯 **الباقات المتوفرة:**\n"
            "🎯 **الباقات الاستثمارية:**\n"
            "☀️ **يومي:** 2 USDT (تجربة)\n"
            "📅 **أسبوعي:** 9 USDT\n"
            "🌙 **شهري:** 30 USDT 🔥 (خصم خاص)\n"
            "🏆 **3 شهور:** 75 USDT\n"
            "💎 **سنوي:** 230 USDT\n\n"
            "🤖 **باقة المحلل فقط:** 1 USDT شهرياً\n\n"

            "🌐 **الشبكة:** TRC20 (Tron)\n"
            "📍 **عنوان المحفظة (اضغط للنسخ):**\n"
            f"`{my_usdt_address}`\n\n"
            "✅ بعد التحويل، يرجى **إرسال صورة الإيصال هنا في البوت**.\n"
            "⏳ جاري التحقق من بلوكتشين فور إرسال الصورة وتفعيل حسابك آلياً."

            )

            bot.reply_to(message, sales_msg, reply_markup=markup, parse_mode="Markdown")

        conn.close()

    except Exception as e:
        print(f"❌ خطأ في معالج المحادثة: {e}")
        bot.reply_to(message, "عذراً، واجهت مشكلة تقنية بسيطة. حاول ثانية لاحقاً.")
# 5. التشغيل النهائي
if __name__ == "__main__":
    # تشغيل محرك الرادار في خيط منفصل (Thread)
    radar_thread = threading.Thread(target=run_radar_loop)
    radar_thread.daemon = True
    radar_thread.start()

    print("🚀 البوت والمنصة قيد الاستماع الآن... جرب إرسال /start")

    while True:
        try:
            bot.polling(non_stop=True, timeout=90, long_polling_timeout=30)
        except Exception as e:
            print(f"⚠️ انقطع الاتصال، إعادة المحاولة... {e}")
            time.sleep(5)




