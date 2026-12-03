from typing import Annotated

from fastapi import Depends, Request

from giftai.cards.service import CardMessageService
from giftai.db.session import SessionDep
from giftai.llm.dependencies import ChatModelDep


def get_card_message_service(
    request: Request, session: SessionDep, model: ChatModelDep
) -> CardMessageService:
    turns_per_day: int = request.app.state.agent_turns_per_day
    return CardMessageService(session, model, turns_per_day)


CardMessageServiceDep = Annotated[CardMessageService, Depends(get_card_message_service)]
