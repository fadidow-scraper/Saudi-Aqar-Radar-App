import os
import pandas as pd
import re
from sqlalchemy import create_engine
from arabic_reshaper import reshape


# دالة معالجة النصوص العربية (مفيدة للرسائل والتقارير)
def fix_arabic(text):
    if not text or text == "None": return ""
    return reshape(str(text))


def get_district_name(text):
    """دالة استخراج اسم الحي بدقة"""
    match = re.search(r'حي\s+([^\s،,]+(\s+[^\s،,]+)?)', str(text))
    return match.group(1) if match else "غير محدد"


def run_full_analysis():
    try:
        db_path = "sqlite:///./real_estate.db"
        engine = create_engine(db_path)

        # قراءة البيانات
        df = pd.read_sql("SELECT * FROM saudi_properties", engine)

        if df.empty:
            return {}

        # 1. تنظيف البيانات الأساسية
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df['area'] = pd.to_numeric(df['area'], errors='coerce')
        df = df[(df['area'] > 20) & (df['price'] > 30000)].dropna(subset=['price', 'area'])

        # 2. استخراج الحي وسعر المتر
        df['price_per_meter'] = df['price'] / df['area']
        df['district'] = df['location'].apply(get_district_name)

        # 3. إزالة "القيم الشاذة" (Outliers) لضمان عدم تأثر المتوسط بأسعار وهمية
        def remove_outliers(group):
            if len(group) < 3: return group
            low = group['price_per_meter'].quantile(0.05)
            high = group['price_per_meter'].quantile(0.95)
            return group[(group['price_per_meter'] >= low) & (group['price_per_meter'] <= high)]

        df_filtered = df.groupby(['district', 'property_type'], group_keys=True).apply(lambda x: remove_outliers(x), include_groups=False).reset_index()

        # 4. حساب المتوسط والعدد لكل (حي + نوع)
        stats = df_filtered.groupby(['district', 'property_type'])['price_per_meter'].agg(
            ['mean', 'count']).reset_index()

        # تحويل النتائج لقاموس سهل الاستخدام
        averages_dict = {}
        for _, row in stats.iterrows():
            averages_dict[(row['district'], row['property_type'])] = {
                'avg': row['mean'],
                'count': row['count']
            }

        print(f"📊 تم تحديث رادار السوق: تم تحليل {len(averages_dict)} تصنيف حي/نوع.")
        return averages_dict

    except Exception as e:
        print(f"❌ خطأ في محرك التحليل: {e}")
        return {}




