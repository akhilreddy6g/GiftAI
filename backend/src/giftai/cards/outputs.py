from pydantic import BaseModel, Field


class CardNote(BaseModel):
    text: str = Field(
        description="The note for the gift card: two to four short sentences, no signature."
    )
