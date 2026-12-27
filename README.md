\# Tomato Live – Food Delivery Dispatch and Live Tracking Backend



\## Project Overview

Tomato Live is a backend application built using Python and FastAPI for food delivery order management, automatic rider assignment, and delivery tracking.



The system assigns the nearest available rider when an order is ready and manages rider capacity throughout the delivery process.



\## Technologies Used

\- Python

\- FastAPI

\- PostgreSQL

\- SQLAlchemy

\- Pydantic

\- Uvicorn

\- REST API



\## Features

\- Create and retrieve food delivery orders.

\- Register delivery riders.

\- Update rider GPS locations.

\- Automatically assign the nearest available rider.

\- Manage rider order capacity.

\- Process orders using a background dispatch worker and queue.

\- Track rider location and estimated delivery time.

\- Validate order status transitions.

\- Complete deliveries and release rider capacity.



\## Order Workflow

`PLACED → PREPARING → READY → ASSIGNED → PICKED\_UP → DELIVERED`



\## API Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | `/` | Welcome message |

| GET | `/health` | Health check |

| POST | `/api/orders` | Create an order |

| GET | `/api/orders/{order\_id}` | Get order details |

| POST | `/api/orders/{order\_id}/status` | Update order status |

| POST | `/api/riders` | Register a rider |

| PUT | `/api/riders/{rider\_id}/location` | Update rider location |

| POST | `/api/orders/{order\_id}/assign-rider` | Assign a rider manually |

| GET | `/api/orders/{order\_id}/tracking` | Track an order |

| POST | `/api/orders/{order\_id}/complete` | Complete a delivery |



\## Installation and Setup



\### 1. Clone the repository

```bash

git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd tomato-live

```



\### 2. Create a virtual environment

```bash

python -m venv venv

```



\### 3. Activate the environment



Windows:

```bash

venv\\Scripts\\activate

```



\### 4. Install dependencies

```bash

pip install -r requirements.txt

```



\### 5. Configure environment variables



Create a `.env` file in the project folder using `.env.example` as a template.



Update the database credentials for your local PostgreSQL installation.



\### 6. Run the application

```bash

uvicorn main:app --reload

```



\### 7. Open API documentation

Visit:



`http://127.0.0.1:8000/docs`



\## Database

The project uses PostgreSQL with SQLAlchemy ORM to store orders and rider information.



\## Testing

The following workflows have been tested through FastAPI Swagger documentation:

\- Order creation and retrieval.

\- Rider registration and location updates.

\- Automatic rider assignment.

\- Order status validation.

\- Delivery completion.

\- Rider capacity release.



\## Project Status

Local backend prototype with PostgreSQL integration and asynchronous background dispatch.



\## Future Improvements

\- Persistent message queue.

\- Real-time tracking updates.

\- Cloud deployment.

\- Frontend integration.

\- Production-scale performance improvements.



\## Author

Sandhya S



