"""Pydantic request / response schemas."""

from pydantic import BaseModel


class BuyRequest(BaseModel):
    user_id: str


class BuyResponse(BaseModel):
    status: str
    user_id: str
    remaining: int


class StockResponse(BaseModel):
    remaining: int


class InitResponse(BaseModel):
    status: str
    stock: int
