import os
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 1. جلب الرابط من Render (إذا كان موجوداً)
# وإذا لم يكن موجوداً (على لابتوبك) استخدم الرابط المباشر
NEON_DIRECT_URL = "postgresql://neondb_owner:npg_4BrWxQnT8hZq@ep-muddy-tree-al5y97xf-pooler.c-3.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

DATABASE_URL = os.getenv("DATABASE_URL", NEON_DIRECT_URL)

# 2. تصحيح البروتوكول (ضروري لـ SQLAlchemy)
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# 3. إنشاء الاتصال
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# تعريف الجدول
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

# إنشاء الجداول فوراً في Neon
Base.metadata.create_all(bind=engine)

def save_data_to_sql(data):
    if not data: return
    db = SessionLocal()
    for item in data:
        try:
            exists = db.query(PropertyModel).filter(PropertyModel.link == item.get('link')).first()
            if not exists:
                db.add(PropertyModel(**item))
                db.commit()
        except:
            db.rollback()
    db.close()




