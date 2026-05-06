import cloudscraper
import logging
import time
import random
import re
import urllib3
from bs4 import BeautifulSoup
from config import MAX_RETRIES, RETRY_DELAY, TIMEOUT

# تعطيل تحذيرات SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class saudirealestateScraper:
    def __init__(self):
        # استخدام cloudscraper لتجاوز حماية Cloudflare و 403
        # تم ضبطه ليعمل كمتصفح Chrome على Windows
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'desktop': True
            }
        )
        logging.info("🚀 تم تشغيل محرك السحب المطور (Bypass Mode).")

    def fetch_page(self, url):
        """جلب الصفحة باستخدام محرك تخطي الحماية مع تأخير عشوائي"""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                # 🛑 أهم خطوة: تأخير عشوائي طويل (15-30 ثانية) للتمويه البشري
                wait_time = random.uniform(15, 30)
                logging.info(f"⏳ محاولة {attempt}: الانتظار {wait_time:.1f} ثانية...")
                time.sleep(wait_time)

                # تنفيذ الطلب باستخدام السكرابر المطور
                response = self.scraper.get(url, timeout=TIMEOUT)

                if response.status_code == 200:
                    if len(response.text) > 1000:
                        return response.text
                    else:
                        logging.warning("⚠️ الصفحة فارغة تقريباً، قد يكون هناك حظر جزئي.")

                logging.warning(f"⚠️ محاولة {attempt}: كود الحالة {response.status_code}")

                # إذا استمر الحظر، نضاعف وقت الانتظار
                if response.status_code == 403:
                    logging.error("🚫 حظر 403: يرجى التحقق من سيرفر الـ VPN وتغيير الدولة.")
                    time.sleep(RETRY_DELAY * 2)

            except Exception as e:
                logging.error(f"❌ خطأ في الاتصال: {e}")
                time.sleep(RETRY_DELAY)

        return None

    def _clean_number(self, text):
        """دالة استخراج الأرقام"""
        if not text: return 0
        nums = re.sub(r'[^0-9]', '', str(text))
        return int(nums) if nums else 0


    def parse_real(self, html_content):
        """تحليل الـ HTML واستخراج البيانات مع فلترة الأصفار وإصلاح الروابط"""
        soup = BeautifulSoup(html_content, 'lxml')
        estate_containers = soup.find_all('a', class_='no-underline')
        extracted_estate = []

        for container in estate_containers:
            try:
                # 1. استخراج العنوان أولاً لفحصه
                title_span = container.find('span', class_='line-clamp-1')
                full_title = title_span.get_text(strip=True) if title_span else ""

                # 🛑 الحل: إذا كان العقار للإيجار، تخطاه فوراً ولا تحلله
                if "إيجار" in full_title or "للايجار" in full_title:
                    continue

                # 2. استخراج السعر والتحقق منه
                price_p = container.find('p', class_='text-brand font-bold')
                raw_price = price_p.get_text(strip=True) if price_p else ""
                clean_price = self._clean_number(raw_price)

                if clean_price <= 0:
                    continue

                # 3. استخراج الموقع ونوع العقار
                if " في " in full_title:
                    parts = full_title.split(" في ", 1)
                    prop_type = parts[0].strip()
                    prop_location = parts[1].strip()
                else:
                    prop_type = full_title
                    prop_location = "غير محدد"

                # 4. استخراج المواصفات
                specs_list = container.find('ul')
                specs = specs_list.find_all('li') if specs_list else []
                area = self._clean_number(specs[0].get_text(strip=True)) if len(specs) > 0 else 0

                if clean_price <= 0 or area <= 0:
                    continue

                    # --- 🚀 تطوير المنطق الذكي لتصحيح السعر (الحل الجذري) ---
                    # إذا كان السعر المدخل أقل من 10,000 ريال، فهو حتماً "سعر متر" وليس سعراً إجمالياً
                if clean_price < 10000:
                    clean_price = clean_price * area

                    # إضافي: إذا كان السعر الإجمالي بعد الحساب ما زال غير منطقي (أقل من 30 ألف ريال مثلاً)
                if clean_price < 30000:
                    continue



                bedrooms = self._clean_number(specs[1].get_text(strip=True)) if len(specs) > 1 else 0
                bathrooms = self._clean_number(specs[2].get_text(strip=True)) if len(specs) > 2 else 0

                if any(x in prop_type for x in ["أرض", "مزرعة", "ارض"]):
                    bedrooms, bathrooms = 0, 0

                # 5. استخراج الروابط والصور
                href = container.get('href')

                prop_link = f"https://aqar.fm{href}" if href and href.startswith('/') else href
                img_tag = container.find('img', src=True)
                prop_img = img_tag['src'] if img_tag else ""

                if prop_img:
                    if prop_img.startswith('//'):
                        prop_img = 'https:' + prop_img
                    elif not prop_img.startswith('http'):
                        prop_img = 'https://aqar.fm' + prop_img

                # 6. الحفظ
                extracted_estate.append({
                    "property_type": prop_type,
                    "area": area,
                    "bedrooms": bedrooms,
                    "bathrooms": bathrooms,
                    "price": clean_price,
                    "reliability": "موثق" if "موثق" in full_title else "غير محدد",
                    "location": prop_location,
                    "link": prop_link,
                    "image": prop_img
                })

            except Exception:
                continue

        return extracted_estate











