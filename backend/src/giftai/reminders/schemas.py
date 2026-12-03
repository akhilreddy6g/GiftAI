import uuid
from datetime import date

from pydantic import BaseModel

from giftai.gifting import Occasion


class UpcomingOccasion(BaseModel):
    chat_id: uuid.UUID
    title: str
    occasion: Occasion | None
    occasion_date: date
    # The last day to order with ordinary shipping; today once that has passed.
    order_by: date
    days_until: int


class UpcomingList(BaseModel):
    items: list[UpcomingOccasion]
