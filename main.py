
import asyncio
from math import radians, sin, cos, sqrt, atan2
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from database import engine, SessionLocal, Base
from models import Order, Rider


app = FastAPI(
    title="Tomato Live API",
    description="Food Delivery Dispatch and Live Tracking Backend",
    version="2.2.1"
)


# STARTUP AND SHUTDOWN

@app.on_event("startup")
async def startup():
    Base.metadata.create_all(bind=engine)
    app.state.dispatch_queue = asyncio.Queue()
    app.state.dispatch_task = asyncio.create_task(dispatch_worker())


@app.on_event("shutdown")
async def shutdown():
    task = getattr(app.state, "dispatch_task", None)

    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


# REQUEST MODELS

class OrderRequest(BaseModel):
    customer_id: int = Field(gt=0)
    restaurant_id: int = Field(gt=0)
    restaurant_latitude: float = Field(ge=-90, le=90)
    restaurant_longitude: float = Field(ge=-180, le=180)
    customer_latitude: float = Field(ge=-90, le=90)
    customer_longitude: float = Field(ge=-180, le=180)
    food_item: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    total: float = Field(gt=0)


class RiderRequest(BaseModel):
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    capacity: int = Field(default=2, ge=1)


class LocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


# DATABASE RECORD CONVERSION

def order_to_dict(order):
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "restaurant_latitude": order.restaurant_latitude,
        "restaurant_longitude": order.restaurant_longitude,
        "customer_latitude": order.customer_latitude,
        "customer_longitude": order.customer_longitude,
        "food_item": order.food_item,
        "quantity": order.quantity,
        "total": order.total,
        "status": order.status,
        "rider_id": order.rider_id
    }


def rider_to_dict(rider):
    return {
        "id": rider.id,
        "name": rider.name,
        "latitude": rider.latitude,
        "longitude": rider.longitude,
        "capacity": rider.capacity,
        "active_orders": rider.active_orders,
        "available": rider.active_orders < rider.capacity
    }


# DISTANCE CALCULATION

def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return R * c


# DELIVERY ETA

def calculate_eta(distance_km):
    average_speed = 25
    eta_minutes = (distance_km / average_speed) * 60
    return max(1, round(eta_minutes))


# AUTOMATIC RIDER ASSIGNMENT

def assign_nearest_rider(order_id):

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )

        if order is None:
            return "not_found"

        if order.rider_id is not None:
            return "already_assigned"

        if order.status != "READY":
            return "not_ready"

        available_riders = (
            db.query(Rider)
            .filter(Rider.active_orders < Rider.capacity)
            .with_for_update()
            .all()
        )

        if not available_riders:
            return "no_rider"

        nearest_rider = min(
            available_riders,
            key=lambda rider: calculate_distance(
                order.restaurant_latitude,
                order.restaurant_longitude,
                rider.latitude,
                rider.longitude
            )
        )

        order.rider_id = nearest_rider.id
        order.status = "ASSIGNED"

        nearest_rider.active_orders += 1

        nearest_rider.available = (
            nearest_rider.active_orders < nearest_rider.capacity
        )

        db.commit()

        print(
            f"Order {order_id} assigned to "
            f"{nearest_rider.name}"
        )

        return "assigned"

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# BACKGROUND DISPATCH WORKER

async def dispatch_worker():

    print("Tomato Live background dispatch worker started!")

    queue = app.state.dispatch_queue

    while True:

        order_id = await queue.get()

        try:
            result = await asyncio.to_thread(
                assign_nearest_rider,
                order_id
            )

            if result == "no_rider":

                print(
                    f"No available rider for order {order_id}. "
                    "Retrying in 5 seconds."
                )

                await asyncio.sleep(5)

                db = SessionLocal()

                try:
                    order = (
                        db.query(Order)
                        .filter(Order.id == order_id)
                        .first()
                    )

                    if (
                        order is not None
                        and order.status == "READY"
                        and order.rider_id is None
                    ):
                        await queue.put(order_id)

                finally:
                    db.close()

            elif result == "assigned":
                print(f"Dispatch completed for order {order_id}")

            else:
                print(
                    f"Dispatch skipped for order {order_id}: {result}"
                )

        except Exception as e:
            print(f"Dispatch error: {e}")

        finally:
            queue.task_done()


# HOME API

@app.get("/")
def home():
    return {
        "message": "Welcome to Tomato Live Backend!",
        "status": "Running"
    }


# HEALTH API

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# CREATE ORDER API

@app.post("/api/orders", status_code=201)
def create_order(order: OrderRequest):

    db = SessionLocal()

    try:
        new_order = Order(
            id=str(uuid4()),
            customer_id=order.customer_id,
            restaurant_id=order.restaurant_id,
            restaurant_latitude=order.restaurant_latitude,
            restaurant_longitude=order.restaurant_longitude,
            customer_latitude=order.customer_latitude,
            customer_longitude=order.customer_longitude,
            food_item=order.food_item,
            quantity=order.quantity,
            total=order.total,
            status="PLACED",
            rider_id=None
        )

        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        return {
            "message": "Order created successfully!",
            "order": order_to_dict(new_order)
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# GET ORDER API

@app.get("/api/orders/{order_id}")
def get_order(order_id: str):

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .first()
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        return order_to_dict(order)

    finally:
        db.close()


# UPDATE ORDER STATUS API

@app.post("/api/orders/{order_id}/status")
async def update_order_status(order_id: str, status: str):

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        allowed_transitions = {
            "PLACED": ["PREPARING"],
            "PREPARING": ["READY"],
            "READY": ["ASSIGNED"],
            "ASSIGNED": ["PICKED_UP"],
            "PICKED_UP": [],
            "DELIVERED": []
        }

        if status not in allowed_transitions:
            raise HTTPException(
                status_code=400,
                detail="Invalid order status"
            )

        previous_status = order.status

        # PREVENT REPEATING THE SAME STATUS

        if status == previous_status:
            raise HTTPException(
                status_code=400,
                detail=f"Order is already in {previous_status} status"
            )

        # VALIDATE ORDER WORKFLOW

        if status not in allowed_transitions[previous_status]:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot change status from "
                    f"{previous_status} to {status}"
                )
            )

        if status == "ASSIGNED" and order.rider_id is None:
            raise HTTPException(
                status_code=400,
                detail="Assign a rider before setting ASSIGNED status"
            )

        order.status = status

        db.commit()
        db.refresh(order)

        result = order_to_dict(order)

        if status == "READY" and previous_status != "READY":

            await app.state.dispatch_queue.put(order_id)

            return {
                "message": "Order is READY and added to dispatch queue!",
                "order": result
            }

        return {
            "message": "Order status updated successfully!",
            "order": result
        }

    finally:
        db.close()


# REGISTER RIDER API

@app.post("/api/riders", status_code=201)
def register_rider(rider: RiderRequest):

    db = SessionLocal()

    try:
        new_rider = Rider(
            id=str(uuid4()),
            name=rider.name,
            latitude=rider.latitude,
            longitude=rider.longitude,
            capacity=rider.capacity,
            active_orders=0,
            available=True
        )

        db.add(new_rider)
        db.commit()
        db.refresh(new_rider)

        return {
            "message": "Rider registered successfully!",
            "rider": rider_to_dict(new_rider)
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# UPDATE RIDER LOCATION API

@app.put("/api/riders/{rider_id}/location")
def update_rider_location(
    rider_id: str,
    location: LocationRequest
):

    db = SessionLocal()

    try:
        rider = (
            db.query(Rider)
            .filter(Rider.id == rider_id)
            .first()
        )

        if rider is None:
            raise HTTPException(
                status_code=404,
                detail="Rider not found"
            )

        rider.latitude = location.latitude
        rider.longitude = location.longitude

        db.commit()
        db.refresh(rider)

        return {
            "message": "Rider location updated successfully!",
            "rider": rider_to_dict(rider)
        }

    finally:
        db.close()


# MANUAL RIDER ASSIGNMENT API

@app.post("/api/orders/{order_id}/assign-rider")
def assign_rider(order_id: str):

    result = assign_nearest_rider(order_id)

    if result == "not_found":
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if result == "already_assigned":
        raise HTTPException(
            status_code=400,
            detail="Rider already assigned to this order"
        )

    if result == "not_ready":
        raise HTTPException(
            status_code=400,
            detail="Order must be READY before rider assignment"
        )

    if result == "no_rider":
        raise HTTPException(
            status_code=404,
            detail="No available riders with free capacity"
        )

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .first()
        )

        rider = (
            db.query(Rider)
            .filter(Rider.id == order.rider_id)
            .first()
        )

        distance = calculate_distance(
            order.restaurant_latitude,
            order.restaurant_longitude,
            rider.latitude,
            rider.longitude
        )

        return {
            "message": "Nearest rider assigned successfully!",
            "order": order_to_dict(order),
            "assigned_rider": rider_to_dict(rider),
            "distance_km": round(distance, 2)
        }

    finally:
        db.close()


# CUSTOMER LIVE TRACKING API

@app.get("/api/orders/{order_id}/tracking")
def track_order(order_id: str):

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .first()
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.rider_id is None:
            raise HTTPException(
                status_code=400,
                detail="No rider assigned to this order yet"
            )

        rider = (
            db.query(Rider)
            .filter(Rider.id == order.rider_id)
            .first()
        )

        if rider is None:
            raise HTTPException(
                status_code=404,
                detail="Assigned rider not found"
            )

        distance = calculate_distance(
            rider.latitude,
            rider.longitude,
            order.customer_latitude,
            order.customer_longitude
        )

        return {
            "message": "Live tracking details retrieved successfully!",
            "order_id": order_id,
            "order_status": order.status,
            "rider_name": rider.name,
            "rider_latitude": rider.latitude,
            "rider_longitude": rider.longitude,
            "distance_to_customer_km": round(distance, 2),
            "estimated_delivery_time_minutes": calculate_eta(distance)
        }

    finally:
        db.close()


# COMPLETE DELIVERY API

@app.post("/api/orders/{order_id}/complete")
def complete_delivery(order_id: str):

    db = SessionLocal()

    try:
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.rider_id is None:
            raise HTTPException(
                status_code=400,
                detail="No rider assigned to this order"
            )

        if order.status != "PICKED_UP":
            raise HTTPException(
                status_code=400,
                detail="Order must be PICKED_UP before delivery completion"
            )

        rider = (
            db.query(Rider)
            .filter(Rider.id == order.rider_id)
            .with_for_update()
            .first()
        )

        if rider is None:
            raise HTTPException(
                status_code=404,
                detail="Assigned rider not found"
            )

        order.status = "DELIVERED"

        rider.active_orders = max(
            0,
            rider.active_orders - 1
        )

        rider.available = (
            rider.active_orders < rider.capacity
        )

        db.commit()
        db.refresh(order)
        db.refresh(rider)

        return {
            "message": "Delivery completed successfully!",
            "order": order_to_dict(order),
            "rider": rider_to_dict(rider)
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
