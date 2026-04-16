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


def run_full_analysis():
    try:
        conn = sqlite3.connect('real_estate_data.db')
        df = pd.read_sql("SELECT * FROM saudi_properties", conn)
        conn.close()

        if df.empty:
            print("⚠️ قاعدة البيانات فارغة.")
            return {}  # إرجاع قاموس فارغ بدل None

        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df['area'] = pd.to_numeric(df['area'], errors='coerce')
        df = df[(df['area'] > 0) & (df['price'] > 0)].dropna(subset=['price', 'area'])

        # حساب سعر المتر
        df['price_per_meter'] = df['price'] / df['area']

        # دالة استخراج اسم الحي (مهمة جداً للمقارنة)
        def get_district_name(text):
            import re
            match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
            return match.group(1) if match else "غير محدد"

        df['district'] = df['location'].apply(get_district_name)

        # تنظيف البيانات واستخراج المتوسطات
        df_cleaned = df[df['price_per_meter'] <= 50000]

        # حساب المتوسط لكل حي
        analysis_result = df_cleaned.groupby('district')['price_per_meter'].mean()

        print("✅ تم تحديث تحليل الأسعار المرجعي.")
        return analysis_result.to_dict()  # إرجاع النتائج للبوت

    except Exception as e:
        print(f"❌ خطأ في التحليل: {e}")
        return {}

        def get_district_name(text):
            match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
            return match.group(1) if match else "غير محدد"

        df['district'] = df['property_type'].apply(get_district_name)
        df_cleaned = df[df['price_per_meter'] <= 50000]
        outliers_count = len(df) - len(df_cleaned)
        print(f"تم استبعاد {outliers_count} قيمة متطرفة.")
        analysis = df_cleaned.groupby('district')['price_per_meter'].agg(['mean', 'count'])
        top_10_districts = analysis.sort_values(by='mean', ascending=False).head(10)
        print(top_10_districts)
        plt.figure(figsize=(12, 8))
        district_labels = [fix_arabic(d) for d in top_10_districts.index]
        bars = plt.barh(district_labels, top_10_districts['mean'], color='coral')
        plot_data = top_10_districts.sort_values(by='mean', ascending=True)
        district_labels = [fix_arabic(d) for d in plot_data.index]
        bars = plt.barh(district_labels, plot_data['mean'], color='coral')
        plt.title(fix_arabic('متوسط سعر المتر حسب الحي (أعلى 10 أحياء)'), fontsize=16)
        plt.xlabel(fix_arabic('متوسط سعر المتر (ريال)'), fontsize=12)
        for bar in bars:
            width = bar.get_width()
            plt.text(width, bar.get_y() + bar.get_height() / 2,
                     s=f'{int(width):,}',
                     va='center', ha='left', fontsize=10, color='black')
        plt.tight_layout()
        plt.show()
    except Exception as e:
        print(f"❌ حدث خطأ في التحليل: {e}")
if __name__ == "__main__":
    run_full_analysis()




