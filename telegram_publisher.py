import requests
import os
import json
import logging
import cloudscraper
from config import api, OpenRouter_api
from analysis import run_full_analysis, get_district_name
import requests


# إعداد الإحصائيات
MARKET_AVERAGES = run_full_analysis()


def get_ai_expert_opinion(data):

    try:
        current_m2 = int(data['price'] / data['area']) if data['area'] > 0 else 0
        scraper = cloudscraper.create_scraper()

        prompt = (
            f"أنت خبير عقاري سعودي. حلل هذه اللقطة باختصار شديد (3 أسطر): "
            f"نوع العقار: {data['property_type']} في {data['location']}. "
            f"المساحة: {data['area']}م، السعر: {data['price']:,} ريال، سعر المتر: {current_m2:,} ريال. "
            f"لماذا هذا صيد ثمين استثمارياً؟ ركز على السعر مقابل الموقع."
        )

        headers = {
            "Authorization": f"Bearer {OpenRouter_api.strip()}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://saudi-aqar-radar.com",
            "X-Title": "Aqar Radar AI"
        }

        payload = {
            "model": "google/gemini-2.0-flash-lite-001",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.5
        }

        response = scraper.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
            timeout=15
        )

        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content'].strip()
    except Exception as e:
        logging.error(f"⚠️ فشل تحليل الذكاء الاصطناعي: {e}")
    return "تم رصد العقار كفرصة استثمارية بناءً على خوارزمية السعر والموقع."


def send_to_telegram(data, market_averages, is_deal=False):

    token = api
    public_chat_id = "@SaudiAqarRadar"
    vip_chat_id = "-1003769785104"

    analysis_text = ""
    ai_opinion = ""

    # تحويل القيم لأرقام لضمان عدم حدوث خطأ حسابي
    price = float(data.get('price', 0))
    area = float(data.get('area', 0))
    price_fmt = f"{int(price):,}" if price > 0 else "اتصل للسعر"
    current_m2 = int(price / area) if area > 0 else 0

    if is_deal:
        target_chat_id = vip_chat_id
        header = "🔥 <b>فرصة لقطة حصرية (VIP)</b> 🔥\n"
        header += "━━━━━━━━━━━━━━━\n"

        district = get_district_name(data['location'])

        # 🟢 الحل الجذري هنا: جلب القيمة مباشرة (سواء كانت رقم أو قاموس)
        # بدلاً من استخدام متغير ثابت، نستخدم المتغير الذي يأتي من دالة start_scraping
        avg_data = market_averages.get((district, data['property_type']))

        if avg_data:
            # التحقق مما إذا كان avg_data رقماً (float) أو قاموساً لتجنب خطأ الـ subscriptable
            avg_price = avg_data.get('avg') if isinstance(avg_data, dict) else avg_data

            if avg_price and avg_price > 0:
                total_savings = int((avg_price - current_m2) * area)
                profit_pct = int(((avg_price - current_m2) / avg_price) * 100)
                analysis_text = (
                    f"✅ <b>الوفـر المالي:</b> {total_savings:,} ريال\n"
                    f"📉 <b>نسبة الخصم:</b> {profit_pct}% عن متوسط الحي\n"
                )

        ai_opinion = f"💡 <b>تحليل الخبير الذكي:</b>\n{get_ai_expert_opinion(data)}\n"
        analysis_text += f"{ai_opinion}━━━━━━━━━━━━━━━\n\n"
        promo_text = ""
    else:
        target_chat_id = public_chat_id
        header = "🏠 <b>إعلان عقاري جديد</b>\n"
        analysis_text = ""
        promo_text = (
            "━━━━━━━━━━━━━━━\n"
            "🎯 <b>هل تبحث عن لقطات بتوفير +15%؟</b>\n"
            "الفرص الحصرية تنشر فقط في قناة VIP. 💎\n"
            "👇 <b>اشترك في الرادار:</b> @AqarRased_bot\n"
            "━━━━━━━━━━━━━━━\n\n"
        )

    caption = (
        f"{header}{promo_text}{analysis_text}"
        f"🏢 <b>النوع:</b> {data['property_type']}\n"
        f"📍 <b>الموقع:</b> {data['location']}\n"
        f"💰 <b>السعر:</b> {price_fmt} ريال\n"
        f"📐 <b>المساحة:</b> {int(area)} م²\n"
        f"📊 <b>سعر المتر:</b> {current_m2:,} ريال\n"
        f"🔗 <a href='{data['link']}'>رابط العقار المباشر</a>"
    )

    inline_buttons = [[{"text": "🔗 تفاصيل الإعلان", "url": data['link']}]]

    if is_deal:

        district = get_district_name(data['location'])
        prop_info = f"{data['property_type']}_{district}".replace(" ", "_")
        inspect_url = f"https://t.me/AqarRased_bot?start=inspect_{prop_info}"
        inline_buttons.append([{"text": "⚡️ اطلب معاينة فورية", "url": inspect_url}])
    else:
        inline_buttons.append([{"text": "💎 اشترك في رادار VIP", "url": "https://t.me/AqarRased_bot?start=buy"}])

    reply_markup = {"inline_keyboard": inline_buttons}

    photo_url = data.get('image', '')
    success = False

    # تحويل البارامترات لنصوص آمنة لتليجرام
    if photo_url and str(photo_url).startswith('http'):
        try:
            payload = {
                'chat_id': target_chat_id,
                'photo': photo_url,
                'caption': caption,
                'parse_mode': 'HTML',
                'reply_markup': json.dumps(reply_markup)
            }
            res = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", data=payload, timeout=30)
            if res.status_code == 200: success = True
        except:
            pass

    if not success:
        try:
            text_payload = {
                'chat_id': target_chat_id,
                'text': caption,
                'parse_mode': 'HTML',
                'reply_markup': json.dumps(reply_markup)
            }
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=text_payload, timeout=30)
        except:
            pass
