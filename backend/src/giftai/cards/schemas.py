from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class CardTone(StrEnum):
    WARM = "warm"
    FUNNY = "funny"
    HEARTFELT = "heartfelt"
    FORMAL = "formal"


class CardMessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: CardTone = CardTone.WARM


class CardMessageRead(BaseModel):
    # Ready to copy into the card; the user edits it as they like.
    text: str
