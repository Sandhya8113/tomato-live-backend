\# Tomato Live – System Architecture



\## 1. Project Overview



Tomato Live is a food delivery backend built using Python, FastAPI and PostgreSQL. It manages orders, rider registration, automatic rider assignment, delivery status updates and customer tracking.



\## 2. System Architecture Diagram



```mermaid

flowchart TD

&#x20;   A\[Customer / API Client] --> B\[FastAPI Application]

&#x20;   B --> C\[(PostgreSQL Database)]

&#x20;   B --> D\[Async Dispatch Queue]

&#x20;   D --> E\[Background Dispatch Worker]

&#x20;   E --> C

&#x20;   E --> F\[Nearest Available Rider Assignment]

&#x20;   F --> C

&#x20;   A --> G\[Order Tracking API]

&#x20;   G --> C

```



\## 3. Technologies Used



\- Python – Backend programming language

\- FastAPI – REST API framework

\- PostgreSQL – Relational database

\- SQLAlchemy – Database ORM

\- Pydantic – Request validation

\- asyncio.Queue – Background dispatch queue

\- Uvicorn – ASGI server



\## 4. Data Model



\### Order



| Field | Description |

|---|---|

| id | Unique order ID |

| customer\_id | Customer identifier |

| restaurant\_id | Restaurant identifier |

| restaurant\_latitude | Restaurant latitude |

| restaurant\_longitude | Restaurant longitude |

| customer\_latitude | Customer latitude |

| customer\_longitude | Customer longitude |

| food\_item | Ordered food |

| quantity | Order quantity |

| total | Order total |

| status | Current order status |

| rider\_id | Assigned rider ID |



\### Rider



| Field | Description |

|---|---|

| id | Unique rider ID |

| name | Rider name |

| latitude | Current latitude |

| longitude | Current longitude |

| capacity | Maximum active orders |

| active\_orders | Current active order count |

| available | Rider availability |



\## 5. Order Workflow



1\. Customer creates an order.

2\. Restaurant prepares the order.

3\. Order status changes to READY.

4\. The order is added to the dispatch queue.

5\. Background worker searches for an available rider.

6\. The nearest eligible rider is assigned.

7\. Rider location can be updated.

8\. Customer can retrieve tracking information and estimated arrival time.

9\. Delivery is completed.

10\. Rider active order count is reduced.



\## 6. Dispatch Logic



The application calculates the distance between the restaurant and available riders using the Haversine formula.



The nearest rider with remaining capacity is selected. Database transactions and row-level locking help prevent simultaneous assignment conflicts.



\## 7. Design Trade-offs and Limitations



\- The current dispatch queue uses asyncio.Queue, which is stored in application memory. Pending tasks can be lost if the application restarts.

\- PostgreSQL stores persistent order and rider information.

\- ETA is estimated using an assumed average speed of 25 km/h.

\- The current implementation is a local prototype, not a production deployment.

\- A persistent queue such as Redis with a dedicated worker could improve reliability and scalability in a production system.



\## 8. Future Improvements



\- Deploy the application to a cloud platform.

\- Introduce a persistent message queue.

\- Add automated unit and integration tests.

\- Improve ETA using real traffic and route information.

\- Add authentication and role-based access control.

