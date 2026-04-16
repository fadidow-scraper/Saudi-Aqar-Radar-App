import logging
import time
from config import BASE_URL, PAGES_COUNT
from scraper import saudirealestateScraper
from storage import save_data_to_sql, save_data_to_excel
from analysis import run_full_analysis
from telegram_publisher import send_to_telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def start_scraping():
    scraper = saudirealestateScraper()
    all_estate_data = []
    logging.info("🚀 بدء عملية سحب ونشر بيانات العقارات السعودية...")

    for page in range(1, PAGES_COUNT + 1):
        url = f"{BASE_URL}?page={page}"
        logging.info(f"🌐 جاري معالجة الصفحة رقم {page}...")

        html = scraper.fetch_page(url)

        if html:
            estates = scraper.parse_real(html)
            if estates:
                # 1. إضافة البيانات للقائمة الكلية
                all_estate_data.extend(estates)

                # 2. حفظ البيانات في قاعدة البيانات
                save_data_to_sql(estates)

                # 3. نشر كل عقار تم سحبه في صفحة التلجرام فوراً
                logging.info(f"📤 جاري نشر {len(estates)} عقار في القناة...")
                for estate in estates:
                    try:
                        send_to_telegram(estate)
                        # انتظار بسيط لتجنب حظر التلجرام (Anti-flood)
                        time.sleep(1)
                    except Exception as e:
                        logging.error(f"❌ فشل نشر عقار: {e}")

                logging.info(f"✅ تم جمع وحفظ ونشر عقارات الصفحة {page}")
        else:
            logging.error(f"❌ فشل جلب الصفحة {page}")

        # انتظار بين الصفحات لمحاكاة سلوك البشر
        time.sleep(2)

    # 4. حفظ النسخة الشاملة في ملف Excel
    save_data_to_excel(all_estate_data, "real_estate_data.xlsx")
    logging.info(f"🏁 انتهت العملية بالكامل! الإجمالي: {len(all_estate_data)} عقار.")

    # 5. تشغيل التحليل البياني النهائي
    logging.info("📊 جاري تشغيل التحليل البياني لمتوسط سعر المتر...")
    try:
        run_full_analysis()
    except Exception as e:
        logging.error(f"❌ حدث خطأ أثناء تشغيل التحليل: {e}")


if __name__ == "__main__":
    start_scraping()

print(f"Success: Data updated at {time.strftime('%Y-%m-%d %H:%M:%S')}")






