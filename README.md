# 🍎 Fruit Shop Microservices

A high-performance, event-driven backend system for an online fruit shop.
Built with **FastAPI**, **RabbitMQ**, **PostgreSQL**, and **Docker**.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.95%2B-green?style=flat&logo=fastapi)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-Event%20Driven-orange?style=flat&logo=rabbitmq)
![Docker](https://img.shields.io/badge/Docker-Enabled-blue?style=flat&logo=docker)

## 🏗 Architecture

The system follows a **Microservices Architecture** pattern. Services communicate asynchronously via RabbitMQ to ensure scalability and decoupling.

### Services Overview:

1.  **Auth Service** (`:8001`): Handles User Registration, Login, and JWT Token issuance.
2.  **Inventory Service** (`:8002`): Manages products and stock (PostgreSQL).
3.  **Payment Service** (`:8003`): Processes payments via **Stripe API** and publishes events to RabbitMQ.
4.  **Notification Service**: A background consumer that listens to `payment.success` events and sends emails (simulated via SMTP).

## 🛠 Tech Stack

* **Core:** Python 3.11, FastAPI, Pydantic
* **Database:** PostgreSQL (Async SQLAlchemy + Alembic)
* **Message Broker:** RabbitMQ (aio-pika)
* **Infrastructure:** Docker, Docker Compose
* **Integrations:** Stripe API, SMTP Email

---

## 🚀 How to Run

### 1. Clone the repository
```bash
git clone [https://github.com/YOUR_USERNAME/fruit-shop.git](https://github.com/YOUR_USERNAME/fruit-shop.git)
cd fruit-shop