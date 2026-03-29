"""
Core inventory business logic.

All Redis interactions for the inventory live here so that
routes stay thin and logic is easy to unit-test.
"""

from app import redis_client
from app.config import INVENTORY_KEY
from app.utils.logger import logger


class PurchaseResult:
    """Value object returned by ``try_purchase``."""

    __slots__ = ("success", "remaining")

    def __init__(self, success: bool, remaining: int) -> None:
        self.success = success
        self.remaining = remaining


async def init_stock(count: int) -> int:
    """
    Set the inventory counter to *count*.

    Returns the value that was set.
    """
    client = redis_client.get()
    await client.set(INVENTORY_KEY, count)
    logger.info("Inventory initialized to %d", count)
    return count


async def get_stock() -> int | None:
    """
    Return the current stock level, or ``None`` if the key does not exist.
    """
    client = redis_client.get()
    value = await client.get(INVENTORY_KEY)
    return int(value) if value is not None else None


async def try_purchase(user_id: str) -> PurchaseResult:
    """
    Attempt to purchase one item using an atomic Redis DECR.

    Algorithm
    ---------
    1. ``DECR inventory_key`` — atomically subtract 1 and get the new value.
    2. If the new value is **>= 0** the purchase succeeds.
    3. If the new value is **< 0** the stock was already exhausted.
       We ``INCR`` to undo the over-decrement and reject the request.

    Because Redis is single-threaded, ``DECR`` is linearizable —
    no two commands can interleave, so overselling is impossible.
    """
    client = redis_client.get()
    new_stock = await client.decr(INVENTORY_KEY)

    if new_stock >= 0:
        logger.info("Purchase OK  | user=%s remaining=%d", user_id, new_stock)
        return PurchaseResult(success=True, remaining=new_stock)

    # Undo the over-decrement so the counter stays at 0.
    await client.incr(INVENTORY_KEY)
    logger.info("Out of stock | user=%s", user_id)
    return PurchaseResult(success=False, remaining=0)
