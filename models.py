
from sqlalchemy import Column, Integer, String, Float, Boolean
from database import Base

class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True, index=True)
    customer_id = Column(Integer)
    restaurant_id = Column(Integer)
    restaurant_latitude = Column(Float)
    restaurant_longitude = Column(Float)
    customer_latitude = Column(Float)
    customer_longitude = Column(Float)
    food_item = Column(String)
    quantity = Column(Integer)
    total = Column(Float)
    status = Column(String, default="PLACED")
    rider_id = Column(String, nullable=True)


class Rider(Base):
    __tablename__ = "riders"

    id = Column(String, primary_key=True, index=True)
    name = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    capacity = Column(Integer, default=2)
    active_orders = Column(Integer, default=0)
    available = Column(Boolean, default=True)
