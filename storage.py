import pandas as pd
import logging
from sqlalchemy import create_engine, UniqueConstraint, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "sqlite:///real_estate_data.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PropertyModel(Base):
    __tablename__ = "saudi_properties"
    id = Column(Integer, primary_key=True, index=True)
    property_type = Column(String)
    area = Column(Integer)
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)
    price = Column(Integer)
    reliability = Column(String)
    location = Column(String)
    # --- الأعمدة الجديدة التي سحبناها من HTML ---
    link = Column(String)
    image = Column(String)
    # ------------------------------------------

    # تم تغيير قيد التكرار ليعتمد على الرابط (Link) لأنه فريد لكل عقار
    __table_args__ = (UniqueConstraint('link', name='_link_uc'),)

# إنشاء الجداول (سيتم إضافة الأعمدة الجديدة إذا كانت القاعدة فارغة)
Base.metadata.create_all(bind=engine)

def save_data_to_sql(data):
    if not data: return
    db = SessionLocal()
    count_added = 0
    count_skipped = 0

    for item in data:
        try:
            new_prop = PropertyModel(
                property_type=str(item.get('property_type', '')),
                area=item.get('area', 0),
                bedrooms=item.get('bedrooms', 0),
                bathrooms=item.get('bathrooms', 0),
                price=item.get('price', 0),
                reliability=str(item.get('reliability', '')),
                location=str(item.get('location', '')),
                link=str(item.get('link', '')),   # حفظ الرابط
                image=str(item.get('image', ''))  # حفظ رابط الصورة
            )
            db.add(new_prop)
            db.commit()
            count_added += 1
        except Exception:
            db.rollback()
            count_skipped += 1
            continue

    db.close()
    logging.info(f"✅ تم حفظ {count_added} عقار جديد. تم تجاهل {count_skipped} (مكرر).")

def save_data_to_excel(data, filename="real_estate_data.xlsx"):
    """حفظ البيانات في Excel للمعاينة اليدوية"""
    if not data: return
    try:
        df = pd.DataFrame(data)
        df.to_excel(filename, index=False, engine='openpyxl')
        logging.info(f"✅ تم تحديث ملف Excel بنجاح.")
    except Exception as e:
        logging.error(f"❌ فشل حفظ Excel: {e}")




