import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import subprocess
import sys
import re

try:
    from arabic_reshaper import reshape
    from bidi.algorithm import get_display
except ImportError:
    print("⏳ جاري تثبيت مكتبات اللغة العربية المفقودة...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "arabic-reshaper", "python-bidi"])
    from arabic_reshaper import reshape
    from bidi.algorithm import get_display


def fix_arabic(text):
    if not text or text == "None": return ""
    return get_display(reshape(str(text)))


def get_district_name(text):
    """دالة استخراج اسم الحي"""
    match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
    return match.group(1) if match else "غير محدد"


def run_full_analysis():
    try:
        conn = sqlite3.connect('real_estate_data.db')
        df = pd.read_sql("SELECT * FROM saudi_properties", conn)
        conn.close()

        if df.empty:
            print("⚠️ قاعدة البيانات فارغة.")
            return {}

        # تنظيف البيانات
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df['area'] = pd.to_numeric(df['area'], errors='coerce')
        df = df[(df['area'] > 0) & (df['price'] > 0)].dropna(subset=['price', 'area'])

        # حساب سعر المتر
        df['price_per_meter'] = df['price'] / df['area']
        df['district'] = df['location'].apply(get_district_name)

        # استبعاد القيم المتطرفة (أعلى من 50 ألف للمتر)
        df_cleaned = df[df['price_per_meter'] <= 50000]

        # حساب المتوسطات
        analysis_result = df_cleaned.groupby('district')['price_per_meter'].mean()

        # --- رسم المخطط البياني (للمنصة) ---
        top_10 = analysis_result.sort_values(ascending=False).head(10)
        plt.figure(figsize=(10, 6))
        district_labels = [fix_arabic(d) for d in top_10.index]
        bars = plt.barh(district_labels, top_10.values, color='coral')
        plt.title(fix_arabic('متوسط سعر المتر حسب الحي'), fontsize=14)
        plt.tight_layout()
        # ملاحظة: plt.show() قد تعطل السيرفر أحياناً، يفضل حفظها كصورة أو حذفها في Render
        # plt.savefig('analysis_chart.png')

        print("✅ تم تحديث تحليل الأسعار المرجعي.")
        return analysis_result.to_dict()  # إرجاع النتائج للبوت

    except Exception as e:
        print(f"❌ خطأ في التحليل: {e}")
        return {}


if __name__ == "__main__":
    results = run_full_analysis()
    print(results)





