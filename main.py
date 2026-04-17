import logging
import time
import re
import os
from config import BASE_URL, PAGES_COUNT
from scraper import saudirealestateScraper
# قمنا بحذف save_data_to_excel لأننا نخزن في السحاب (Neon) الآن
from storage import save_data_to_sql, SessionLocal, PropertyModel, engine, Base
from analysis import run_full_analysis
from telegram_publisher import send_to_telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def get_district_name(text):
    """دالة مساعدة لاستخراج اسم الحي بدقة للمقارنة"""
    match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
    return match.group(1) if match else "غير محدد"

def start_scraping():
    # 🔥 التأكد من إنشاء الجداول في نيون فوراً
    logging.info("🚀 جاري التحقق من قاعدة البيانات وإنشاء الجداول...")
    try:
        Base.metadata.create_all(bind=engine)
        logging.info("✅ قاعدة البيانات (Neon) جاهزة ومستقرة.")
    except Exception as e:
        logging.error(f"❌ فشل الاتصال بقاعدة البيانات: {e}")
        return

    # 1. الحصول على متوسطات السوق
    logging.info("📊 جاري تحليل متوسطات أسعار الأحياء...")
    market_averages = run_full_analysis()

    scraper = saudirealestateScraper()
    logging.info("🚀 بدء عملية رصد العقارات والبحث عن صفقات لقطة...")

    for page in range(1, PAGES_COUNT + 1):
        url = f"{BASE_URL}?page={page}"
        logging.info(f"🌐 جاري فحص الصفحة رقم {page}...")

        html = scraper.fetch_page(url)
        if html:
            estates = scraper.parse_real(html)
            if estates:
                with SessionLocal() as db:
                    for estate in estates:
                        try:
                            # فحص التكرار في Neon
                            already_exists = db.query(PropertyModel).filter(
                                PropertyModel.link == estate['link']).first()
                            if already_exists:
                                continue

                            # منطق تحديد اللقطة
                            is_deal = False
                            district = get_district_name(estate['location'])
                            avg_price_per_meter = market_averages.get(district)

                            if estate['area'] > 0 and estate['price'] > 0:
                                current_m2 = estate['price'] / estate['area']
                                if avg_price_per_meter and current_m2 < (avg_price_per_meter * 0.85):
                                    is_deal = True
                                    logging.info(f"🔥 لقطة في {district}!")

                            # النشر في تلجرام والحفظ في السحاب
                            send_to_telegram(estate, is_deal=is_deal)
                            save_data_to_sql([estate])

                            time.sleep(2) # تأخير للحماية من الحظر
                        except Exception as e:
                            logging.error(f"❌ خطأ في معالجة العقار: {e}")

        # تأخير بين الصفحات لتجنب حظر الـ IP
        time.sleep(10)

    logging.info(f"🏁 انتهت دورة المسح الحالية.")

if __name__ == "__main__":
    start_scraping()







