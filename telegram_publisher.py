import requests


def send_to_telegram(data):
   # بدلاً من وضع التوكن مباشرة، نجعله يقرأ من Render
    token = os.getenv("API_TOKEN")

    chat_id = "@SaudiAqarRadar"

    # 1. تنسيق النص
    price_fmt = f"{int(data['price']):,}" if data['price'] else "اتصل للسعر"
    caption = (
        f"🏠 **{data['property_type']}**\n\n"
        f"📍 **الموقع:** {data['location']}\n"
        f"💰 **السعر:** {price_fmt} ريال\n"
        f"🔗 [رابط العقار]({data['link']})"
    )

    # 2. بناء الأزرار (تأكد من وجود متغير reply_markup)
    reply_markup = {
        "inline_keyboard": [
            [{"text": "🔗 تفاصيل الإعلان", "url": data['link']}],
            [{"text": "💬 اطلب معاينة الآن", "url": "https://t.me/Aqar_Radar_Bot"}]  # ضع يوزر بوتك هنا
        ]
    }

    # 3. الرابط الصحيح (api.telegram.org/bot...)
    url_photo = f"https://api.telegram.org/bot{token}/sendPhoto"

    payload = {
        "chat_id": chat_id,
        "photo": data['image'],
        "caption": caption,
        "parse_mode": "Markdown",
        "reply_markup": reply_markup
    }

    try:
        # محاولة إرسال الصورة
        response = requests.post(url_photo, json=payload)

        # إذا فشلت الصورة (كود الاستجابة ليس 200)، نرسل نصاً فقط كبديل
        if response.status_code != 200:
            url_text = f"https://api.telegram.org/bot{token}/sendMessage"
            text_payload = {
                "chat_id": chat_id,
                "text": caption,
                "parse_mode": "Markdown",
                "reply_markup": reply_markup
            }
            requests.post(url_text, json=text_payload)
            print(f"⚠️ تم إرسال نص فقط بسبب خطأ في الصورة: {response.text}")
        else:
            print(f"✅ تم نشر العقار بنجاح: {data['location']}")

        return response.json()
    except Exception as e:
        print(f"❌ خطأ فادح في الاتصال: {e}")
