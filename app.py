import streamlit as st
import pandas as pd
import os
from sqlalchemy import create_engine

# 1. إعدادات الصفحة
st.set_page_config(page_title="منصة عقارات السعودية الذكية", page_icon="🏠", layout="wide")


# 2. دالة جلب البيانات من PostgreSQL (Neon)
def load_data():
    # جلب الرابط من متغيرات البيئة في Render
    db_url = os.getenv("DATABASE_URL")

    # تأكد من استبدال الرابط أدناه برابط نيون الخاص بك في حال لم تضعه في Render
    if not db_url or db_url == "انسخ_الرابط_الذي_ظهر_لك_هنا":
        db_url = "postgresql://alex:password@ep-lucky-smoke-23456.us-east-1.aws.neon.tech/neondb?sslmode=require"

    # تصحيح البروتوكول ليتناسب مع SQLAlchemy
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)

    try:
        engine = create_engine(db_url)
        df = pd.read_sql("SELECT * FROM saudi_properties", engine)

        # تنظيف البيانات الأساسي
        df['price'] = pd.to_numeric(df['price'], errors='coerce').fillna(0)
        df['area'] = pd.to_numeric(df['area'], errors='coerce').fillna(0)
        return df
    except Exception as e:
        st.error(f"❌ فشل الاتصال بقاعدة البيانات: {e}")
        return pd.DataFrame()


# 3. واجهة المستخدم
df = load_data()

if df.empty:
    st.warning("⚠️ لا توجد بيانات متاحة حالياً. تأكد من تشغيل البوت لسحب العقارات.")
else:
    st.sidebar.header("🔍 ابحث عن عقارك")

    # فلاتر البحث
    locations = df['location'].unique()
    city_filter = st.sidebar.multiselect("اختر الحي/الموقع", options=locations)

    # نطاق السعر
    min_p, max_p = int(df['price'].min()), int(df['price'].max())
    if min_p == max_p: max_p = min_p + 1000
    price_range = st.sidebar.slider("نطاق السعر (ريال)", min_p, max_p, (min_p, max_p))

    # تطبيق الفلاتر
    filtered_df = df[(df['price'] >= price_range[0]) & (df['price'] <= price_range[1])]
    if city_filter:
        filtered_df = filtered_df[filtered_df['location'].isin(city_filter)]

    # 4. الإحصائيات
    st.title("🏠 مؤشر عقارات السعودية الذكي")
    st.markdown(f"**آخر تحديث:** {len(df)} عقار مرصود")
    st.markdown("---")

    c1, c2, c3 = st.columns(3)
    c1.metric("النتائج المطابقة", len(filtered_df))
    avg_p = int(filtered_df['price'].mean()) if len(filtered_df) > 0 else 0
    c2.metric("متوسط السعر", f"{avg_p:,} ريال")
    max_val = int(filtered_df['price'].max()) if len(filtered_df) > 0 else 0
    c3.metric("أعلى سعر", f"{max_val:,} ريال")

    st.markdown("---")

    # 5. عرض العقارات
    st.subheader("📍 العقارات المتاحة")
    cols = st.columns(3)

    for index, row in filtered_df.reset_index().iterrows():
        with cols[index % 3]:
            with st.container(border=True):
                img = row['image'] if row['image'] and str(row['image']) != 'nan' else "https://placeholder.com"
                st.image(img, use_container_width=True)
                st.write(f"### {row['property_type']}")
                st.write(f"📍 **الموقع:** {row['location']}")
                st.write(f"💰 **السعر:** {int(row['price']):,} ريال")
                st.write(f"📐 **المساحة:** {row['area']} م²")

                col_a, col_b = st.columns(2)
                with col_a:
                    st.link_button("🔗 التفاصيل", row['link'])
                with col_b: 
                    wa_number = "0936334225" # ⚠️ ضع رقمك هنا بدون + أو أصفار دولية في البداية
                    wa_msg = f"أهلاً، استفسار عن {row['property_type']} في {row['location']}"
                    # تم تعديل الرابط بإضافة / و ?text= ليعمل بشكل صحيح
                    st.link_button("💬 واتساب", f"https://wa.me{wa_number}?text={wa_msg}")


    # 6. التحليل البياني
    if st.sidebar.checkbox("📊 إحصائيات سعر المتر"):
        st.subheader("📊 متوسط سعر المتر حسب الحي")
        analysis_df = filtered_df[filtered_df['area'] > 0].copy()
        analysis_df['price_per_meter'] = analysis_df['price'] / analysis_df['area']
        chart_data = analysis_df.groupby('location')['price_per_meter'].mean().sort_values()
        st.bar_chart(chart_data)


