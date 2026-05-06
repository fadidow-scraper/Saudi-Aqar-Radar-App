import os
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 1. التغيير إلى قاعدة بيانات محلية (SQLite)
# سيتم إنشاء ملف باسم real_estate.db في مجلد مشروعك تلقائياً
DATABASE_URL = "sqlite:///./real_estate.db"

# 2. إنشاء الاتصال (مع إضافة إعدادات خاصة بـ SQLite لضمان السرعة)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# تعريف الجدول (يبقى كما هو لضمان توافق البيانات المسحوبة)
# ابحث عن تعريف PropertyModel وقم بتحديثه كالتالي:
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
    link = Column(String, unique=True)
    image = Column(String)
    is_vip = Column(Integer, default=0) # 0 للعادي، 1 للقطة VIP ✅


# إنشاء الجداول فوراً في ملف SQLite المحلي
Base.metadata.create_all(bind=engine)


def save_data_to_sql(data):
    if not data: return []
    db = SessionLocal()
    new_properties = []  # قائمة لتخزين العقارات الجديدة فقط

    for item in data:
        try:
            # التأكد أن الرابط غير موجود مسبقاً
            link_exists = db.query(PropertyModel).filter(PropertyModel.link == item.get('link')).first()

            if not link_exists:
                new_prop = PropertyModel(**item)
                db.add(new_prop)
                db.commit()
                # إضافة العقار للقائمة لأنه جديد فعلاً
                new_properties.append(item)
        except Exception as e:
            db.rollback()
            print(f"❌ خطأ في الحفظ: {e}")

    db.close()
    return new_properties  # نعيد فقط الأشياء الجديدة التي لم تكن في القاعدة




