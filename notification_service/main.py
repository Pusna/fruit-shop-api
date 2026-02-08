import asyncio
import logging
from consumer import start_consuming

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        asyncio.run(start_consuming())
    except Exception as e:
        raise logging.error(f"Ошибка в нотификации - {e}")