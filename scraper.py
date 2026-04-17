import requests
from bs4 import BeautifulSoup
import logging
import time
import re
from config import HEADERS, MAX_RETRIES, RETRY_DELAY, TIMEOUT
import random
session = requests.Session()
# في ملف scraper.py
def get_random_headers():
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
        'Mozilla/5.0 (iPhone; CPU iPhone OS 17_4_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Mobile/15E148 Safari/604.1'
    ]
    return {
        'User-Agent': random.choice(user_agents),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://google.com',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }


session.headers.update(HEADERS)


class saudirealestateScraper:
        def fetch_page(self, url):
            """جلب محتوى الصفحة مع تجاوز الحماية باستخدام هويات عشوائية وتأخير زمني"""
            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    # 1. توليد هيدرز عشوائي لكل محاولة
                    current_headers = get_random_headers()
                    
                    # 2. إضافة تأخير عشوائي (بين 3 و 7 ثواني) ليبدو السلوك بشرياً
                    time.sleep(random.uniform(3, 7))
                    
                    # 3. إرسال الطلب بالهيدرز الجديد
                    response = session.get(url, headers=current_headers, timeout=TIMEOUT)
                    
                    if response.status_code == 200:
                        return response.text
                    
                    logging.warning(f"⚠️ محاولة {attempt}: رجعت خطأ {response.status_code}")
                    
                    # إذا كان الخطأ 403، انتظر فترة أطول قليلاً
                    if response.status_code == 403:
                        time.sleep(RETRY_DELAY)
                        
                except requests.exceptions.RequestException as e:
                    logging.error(f"❌ خطأ اتصال في المحاولة {attempt}: {e}")
                
                time.sleep(RETRY_DELAY)
            return None


    def _clean_number(self, text):
        """دالة داخلية (Helper) لاستخراج الأرقام فقط من أي نص"""
        if not text: return 0
        nums = re.sub(r'[^0-9]', '', str(text))
        return int(nums) if nums else 0

    def parse_real(self, html_content):
        """تحليل الـ HTML واستخراج البيانات وتنظيفها وفصل الموقع عن النوع"""
        soup = BeautifulSoup(html_content, 'lxml')

        # البحث عن الحاويات التي تبدأ بـ <a> وتأخذ كلاس no-underline
        estate_containers = soup.find_all('a', class_='no-underline')

        extracted_estate = []
        for container in estate_containers:
            try:
                # 1. سحب السعر وتنظيفه
                price_p = container.find('p', class_='text-brand font-bold')
                raw_price = price_p.get_text(strip=True) if price_p else ""
                clean_price = self._clean_number(raw_price)

                # 2. سحب العنوان بالكامل (Property Type + Location)
                title_span = container.find('span', class_='line-clamp-1')
                full_title = title_span.get_text(strip=True) if title_span else ""

                # --- تطوير فصل الموقع عن النوع ---
                if " في " in full_title:
                    # تقسيم النص عند كلمة " في "
                    parts = full_title.split(" في ", 1)
                    prop_type = parts[0].strip()  # مثلاً: فيلا للبيع
                    prop_location = parts[1].strip()  # مثلاً: شارع المندر، حي الفيصلية
                else:
                    prop_type = full_title
                    prop_location = "غير محدد"
                # -------------------------------

                # 3. سحب المواصفات (المساحة، الغرف، الحمامات)
                specs_list = container.find('ul')
                specs = specs_list.find_all('li') if specs_list else []
                area = self._clean_number(specs[0].get_text(strip=True)) if len(specs) > 0 else 0
                bedrooms = self._clean_number(specs[1].get_text(strip=True)) if len(specs) > 1 else 0
                bathrooms = self._clean_number(specs[2].get_text(strip=True)) if len(specs) > 2 else 0

                # 4. سحب الرابط الأصلي وصورة العقار (إضافة هامة جداً)
                href = container.get('href')
                prop_link = f"https://aqar.fm{href}" if href else ""

                img_tag = container.find('img', src=True)
                prop_img = img_tag['src'] if img_tag else ""

                extracted_estate.append({
                    "property_type": prop_type,
                    "area": area,
                    "bedrooms": bedrooms,
                    "bathrooms": bathrooms,
                    "price": clean_price,
                    "reliability": "موثق" if "موثق" in full_title else "غير محدد",
                    "location": prop_location,  # الآن سيظهر الحي والشارع هنا بوضوح
                    "link": prop_link,
                    "image": prop_img
                })
            except Exception as e:
                # استخدام logging لمعرفة الخطأ دون إيقاف السكريبت
                continue

        return extracted_estate










