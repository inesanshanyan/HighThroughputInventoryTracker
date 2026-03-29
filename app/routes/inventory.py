"""
Inventory API routes.

Thin layer that validates input, delegates to the service, and
returns the appropriate HTTP response.
"""

from fastapi import APIRouter, HTTPException

from app.config import DEFAULT_STOCK
from app.schemas import BuyRequest, BuyResponse, InitResponse, StockResponse
from app.services import inventory as inventory_service

router = APIRouter(tags=["inventory"])


@router.post("/init", response_model=InitResponse)
async def init_inventory(count: int = DEFAULT_STOCK):
    """Initialize (or reset) inventory to *count* items."""
    stock = await inventory_service.init_stock(count)
    return InitResponse(status="initialized", stock=stock)


@router.get("/stock", response_model=StockResponse)
async def get_stock():
    """Return the current remaining stock."""
    remaining = await inventory_service.get_stock()
    if remaining is None:
        raise HTTPException(status_code=404, detail="Inventory not initialized")
    return StockResponse(remaining=remaining)


@router.post("/buy", response_model=BuyResponse)
async def buy_item(request: BuyRequest):
    """
    Attempt to purchase one item.

    Returns 200 on success, 409 when out of stock.
    """
    result = await inventory_service.try_purchase(request.user_id)

    if result.success:
        return BuyResponse(
            status="success",
            user_id=request.user_id,
            remaining=result.remaining,
        )

    raise HTTPException(
        status_code=409,
        detail={
            "status": "out_of_stock",
            "user_id": request.user_id,
            "remaining": 0,
        },
    )
