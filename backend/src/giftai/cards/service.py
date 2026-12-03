import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from giftai.agent.repository import AgentUsageRepository
from giftai.agent.service import ensure_turns_left, profile_for
from giftai.cards.outputs import CardNote
from giftai.cards.prompts import card_prompt
from giftai.cards.schemas import CardMessageRead, CardTone
from giftai.chats.models import Chat
from giftai.core.errors import NotFoundError, ServiceUnavailableError
from giftai.feedback.repository import FeedbackRepository
from giftai.llm.base import ChatModel, LlmMessage, LlmUnavailableError
from giftai.recipients.models import Recipient
from giftai.users.models import User

logger = logging.getLogger(__name__)

MAX_NOTE_LENGTH = 600


class CardMessageService:
    def __init__(self, session: AsyncSession, model: ChatModel | None, turns_per_day: int) -> None:
        self._session = session
        self._model = model
        self._turns_per_day = turns_per_day
        self._recommendations = FeedbackRepository(session)
        self._usage = AgentUsageRepository(session)

    async def write(
        self, user: User, recommendation_id: uuid.UUID, tone: CardTone
    ) -> CardMessageRead:
        """Drafts a card note for one of the user's gift ideas. Counts against the same
        daily allowance as assistant replies."""
        owned = await self._recommendations.owned_recommendations(user.id, [recommendation_id])
        if not owned:
            raise NotFoundError("We couldn't find that gift idea.")
        recommendation = owned[0]
        if self._model is None:
            raise ServiceUnavailableError(
                "The gift assistant is switched off on this server, so it can't write notes."
            )
        now = datetime.now(UTC)
        await ensure_turns_left(self._usage, user, now, self._turns_per_day)

        chat = await self._session.get(Chat, recommendation.chat_id)
        if chat is None:  # deleted mid-request; chats cascade to their recommendations
            raise NotFoundError("We couldn't find that gift idea.")
        recipient = (
            await self._session.get(Recipient, chat.recipient_id) if chat.recipient_id else None
        )
        system = card_prompt(profile_for(chat, recipient), recommendation.product.title, tone)
        # Nothing is held open while the LLM writes.
        await self._session.commit()
        try:
            note = await self._model.generate(
                system, [LlmMessage("user", "Write the note.")], CardNote
            )
        except LlmUnavailableError as error:
            logger.warning("Card message failed: %s", error)
            raise ServiceUnavailableError(
                "The gift assistant is busy right now. Please try again in a minute."
            ) from error

        await self._usage.record_turn(user.id, now.date())
        await self._session.commit()
        return CardMessageRead(text=note.text.strip()[:MAX_NOTE_LENGTH])
