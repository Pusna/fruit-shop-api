from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from contextlib import asynccontextmanager

import models, schemas, database, security
from consumer import start_consuming
import asyncio

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

    task = asyncio.create_task(start_consuming())

    yield


app = FastAPI(title="Inventory Service", lifespan=lifespan)



@app.get("/products", response_model=list[schemas.ProductResponse])
async def get_products(db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.Product))
    return result.scalars().all()


@app.get("/products/{product_id}", response_model=schemas.ProductResponse)
async def get_product(product_id: int, db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(select(models.Product).where(models.Product.id == product_id))
    product = result.scalar_one_or_none()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product Not Found"
        )

    return product



@app.post("/products", response_model=schemas.ProductResponse)
async def create_product(
        product: schemas.ProductCreate,

        current_user_email: str = Depends(security.get_current_user_email),
        db: AsyncSession = Depends(database.get_db)
):
    print(f"Товар добавляет пользователь: {current_user_email}")

    new_product = models.Product(
        name=product.name,
        price=product.price,
        quantity=product.quantity
    )
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    return new_product