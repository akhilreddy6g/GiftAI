import uuid

from fastapi import APIRouter

from giftai.auth.dependencies import CurrentUser
from giftai.cards.dependencies import CardMessageServiceDep
from giftai.cards.schemas import CardMessageCreate, CardMessageRead

router = APIRouter(tags=["cards"])


@router.post(
    "/recommendations/{recommendation_id}/card-message",
    summary="Draft a short note for the gift card that goes with this gift idea",
)
async def write_card_message(
    recommendation_id: uuid.UUID,
    data: CardMessageCreate,
    user: CurrentUser,
    service: CardMessageServiceDep,
) -> CardMessageRead:
    return await service.write(user, recommendation_id, data.tone)
