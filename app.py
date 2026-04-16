import streamlit as st
import sqlite3
import pandas as pd

# 1. إعدادات الصفحة
st.set_page_config(page_title="منصة عقارات السعودية الذكية", page_icon="🏠", layout="wide")


# 2. دالة جلب البيانات من SQL
def load_data():
    conn = sqlite3.connect('real_estate_data.db')
    df = pd.read_sql("SELECT * FROM saudi_properties", conn)
    conn.close()
    # تحويل الأسعار والمساحات لأرقام لضمان عمل الفلاتر
    df['price'] = pd.to_numeric(df['price'], errors='coerce').fillna(0)
    df['area'] = pd.to_numeric(df['area'], errors='coerce').fillna(0)
    return df


# 3. واجهة المستخدم (Sidebar) للفلاتر
st.sidebar.header("🔍 ابحث عن عقارك")
df = load_data()

# فلاتر البحث
city_filter = st.sidebar.multiselect("اختر الحي/الموقع", options=df['location'].unique())

# تحديد نطاق السعر ديناميكياً
min_p, max_p = int(df['price'].min()), int(df['price'].max())
if min_p == max_p: max_p = min_p + 1000  # لتجنب خطأ السلايدر إذا تساوت القيم

price_range = st.sidebar.slider("نطاق السعر (ريال)", min_p, max_p, (min_p, max_p))

# تطبيق الفلاتر
filtered_df = df[(df['price'] >= price_range[0]) & (df['price'] <= price_range[1])]
if city_filter:
    filtered_df = filtered_df[filtered_df['location'].isin(city_filter)]

# 4. العنوان الرئيسي وإحصائيات سريعة
st.title("🏠 مؤشر عقارات السعودية الذكي")
st.markdown(f"**آخر تحديث للبيانات:** {len(df)} عقار متاح")
st.markdown("---")

col1, col2, col3 = st.columns(3)
col1.metric("إجمالي النتائج", len(filtered_df))
col2.metric("متوسط السعر", f"{int(filtered_df['price'].mean()):,} ريال")
col3.metric("أعلى سعر", f"{int(filtered_df['price'].max()):,} ريال")

st.markdown("---")

# 5. عرض العقارات في كروت (Cards)
st.subheader("📍 العقارات المطابقة للبحث")
cols = st.columns(3)

for index, row in filtered_df.iterrows():
    with cols[index % 3]:
        with st.container(border=True):  # إضافة إطار للكرت ليظهر بشكل أجمل
            # عرض الصورة
            img_url = row['image'] if row['image'] else "https://placeholder.com"
            st.image(img_url, use_container_width=True)

            st.write(f"### {row['property_type']}")
            st.write(f"📍 **الموقع:** {row['location']}")
            st.write(f"💰 **السعر:** {int(row['price']):,}")
            st.write(f"📐 **المساحة:** {row['area']} م²")

            col_a, col_b = st.columns(2)
            with col_a:
                st.link_button("🔗 تفاصيل العقار", row['link'])
            with col_b:
                # تصحيح رابط الواتساب (استبدل الرقم برقمك الحقيقي)
                wa_msg = f"استفسار بخصوص: {row['property_type']} في {row['location']}"
                st.link_button("💬 واتساب", f"https://wa.me{wa_msg}")

# 6. التحليل البياني
st.sidebar.markdown("---")
if st.sidebar.checkbox("📊 إظهار تحليلات الأسعار"):
    st.subheader("📊 متوسط سعر المتر حسب الموقع")
    # تجنب القسمة على صفر
    analysis_df = filtered_df[filtered_df['area'] > 0].copy()
    analysis_df['price_per_meter'] = analysis_df['price'] / analysis_df['area']
    chart_data = analysis_df.groupby('location')['price_per_meter'].mean().sort_values()
    st.bar_chart(chart_data)


