import os
from dotenv import load_dotenv
BASE_URL = "https://sa.aqar.fm/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA/"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7',
    'Referer': 'https://google.com'
}
load_dotenv()

# الآن نستدعي المتغيرات
api = os.getenv("TELEGRAM_BOT_TOKEN")
OpenRouter_api = os.getenv("OPENROUTER_API_KEY")
MAX_RETRIES = 5  # قمنا بزيادة المحاولات قليلاً لضمان الاستقرار
RETRY_DELAY = 15 # زيادة وقت الانتظار لتجنب حظر الـ IP المنزلي
TIMEOUT = 60
PAGES_COUNT = 200
FREE_LIMIT = 10  # قم بتغييرها من 20 إلى

# أسماء الملفات المحلية التي سيتم إنشاؤها في مجلد مشروعك
OUTPUT_FILE = "real_estate_data.xlsx"
DB_FILE = "real_estate.db"
