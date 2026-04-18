import requests
import os  # أضفنا هذه المكتبة المفقودة

def send_to_telegram(data, is_deal=False):  # أضفنا is_deal هنا
    token = os.getenv("API_TOKEN")
    chat_id = "@SaudiAqarRadar"

    # تمييز الصفقات "اللقطة" بصرياً
    deal_header = "🔥 **فرصة لقطة (أقل من سعر السوق)** 🔥\n\n" if is_deal else ""
    
    price_fmt = f"{int(data['price']):,}" if data['price'] and data['price'] > 0 else "اتصل للسعر"
    
    caption = (
        f"{deal_header}"
        f"🏠 **{data['property_type']}**\n\n"
        f"📍 **الموقع:** {data['location']}\n"
        f"💰 **السعر:** {price_fmt} ريال\n"
        f"🔗 [رابط العقار]({data['link']})"
    )

    reply_markup = {
        "inline_keyboard": [
            [{"text": "🔗 تفاصيل الإعلان", "url": data['link']}],
            [{"text": "💬 اطلب معاينة الآن", "url": "https://t.me"}]
        ]
    }

    # تصحيح الرابط بإضافة api. و كلمة /bot
    url_photo = f"https://telegram.org{token}/sendPhoto"
    payload = {
        "chat_id": chat_id,
        "photo": data['image'],
        "caption": caption,
        "parse_mode": "Markdown",
        "reply_markup": reply_markup
    }

    try:
        response = requests.post(url_photo, json=payload)
        if response.status_code != 200:
            # تصحيح الرابط الاحتياطي أيضاً
            url_text = f"https://telegram.org{token}/sendMessage"
            text_payload = {"chat_id": chat_id, "text": caption, "parse_mode": "Markdown", "reply_markup": reply_markup}
            requests.post(url_text, json=text_payload)
            print(f"⚠️ تم إرسال نص فقط: {data['location']}")
        else:
            print(f"✅ تم النشر في القناة: {data['location']}")
        return response.json()
    except Exception as e:
        print(f"❌ خطأ في الاتصال بتلجرام: {e}")
        return None



        return response.json()
    except Exception as e:
        print(f"❌ خطأ فادح في الاتصال: {e}")
