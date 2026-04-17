import os
import pandas as pd
import matplotlib.pyplot as plt
import re
from sqlalchemy import create_engine
from arabic_reshaper import reshape


# دالة معالجة النصوص العربية بدون مكتبة bidi المسببة للمشاكل
def fix_arabic(text):
    if not text or text == "None": return ""
    return reshape(str(text))


def get_district_name(text):
    """دالة استخراج اسم الحي بدقة"""
    match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
    return match.group(1) if match else "غير محدد"


def run_full_analysis():
    try:
        # 1. الربط مع قاعدة بيانات Neon (PostgreSQL) بدلاً من SQLite
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            print("⚠️ لم يتم العثور على DATABASE_URL")
            return {}

        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql://", 1)

        engine = create_engine(db_url)
        df = pd.read_sql("SELECT * FROM saudi_properties", engine)

        if df.empty:
            print("⚠️ قاعدة البيانات فارغة.")
            return {}

        # 2. تنظيف البيانات
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df['area'] = pd.to_numeric(df['area'], errors='coerce')
        df = df[(df['area'] > 0) & (df['price'] > 0)].dropna(subset=['price', 'area'])

        # 3. حساب سعر المتر
        df['price_per_meter'] = df['price'] / df['area']
        df['district'] = df['location'].apply(get_district_name)

        # استبعاد القيم المتطرفة
        df_cleaned = df[df['price_per_meter'] <= 50000]

        # 4. حساب المتوسطات
        analysis_result = df_cleaned.groupby('district')['price_per_meter'].mean()

        # 5. رسم المخطط (اختياري - تم تعطيل إظهار الصورة لعدم تعطيل السيرفر)
        # top_10 = analysis_result.sort_values(ascending=False).head(10)
        # plt.figure(figsize=(10, 6))
        # district_labels = [fix_arabic(d) for d in top_10.index]
        # plt.barh(district_labels, top_10.values, color='coral')
        # plt.title(fix_arabic('متوسط سعر المتر حسب الحي'))
        # plt.tight_layout()
        # plt.savefig('analysis_chart.png') # حفظ كصورة بدلاً من Show

        print(f"✅ تم تحديث تحليل {len(df_cleaned)} عقار بنجاح.")
        return analysis_result.to_dict()

    except Exception as e:
        print(f"❌ خطأ في التحليل: {e}")
        return {}


if __name__ == "__main__":
    results = run_full_analysis()
    print(results)




