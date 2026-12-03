from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from giftai.agent.graph import order_by_date
from giftai.chats.models import Chat
from giftai.reminders.schemas import UpcomingList, UpcomingOccasion
from giftai.users.models import User

# How far ahead the app looks, and how many occasions it lists at most.
LOOKAHEAD_DAYS = 60
MAX_UPCOMING = 10


class ReminderService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upcoming(self, user: User, today: date | None = None) -> UpcomingList:
        """Occasions in the next two months, soonest first."""
        today = today or datetime.now(UTC).date()
        chats = await self._session.scalars(
            select(Chat)
            .where(
                Chat.user_id == user.id,
                Chat.occasion_date >= today,
                Chat.occasion_date <= today + timedelta(days=LOOKAHEAD_DAYS),
            )
            .order_by(Chat.occasion_date, Chat.updated_at.desc())
            .limit(MAX_UPCOMING)
        )
        items = []
        for chat in chats:
            occasion_date = chat.occasion_date
            order_by = order_by_date(occasion_date, today)
            if occasion_date is None or order_by is None:  # excluded by the query
                continue
            items.append(
                UpcomingOccasion(
                    chat_id=chat.id,
                    title=chat.title,
                    occasion=chat.occasion,
                    occasion_date=occasion_date,
                    order_by=order_by,
                    days_until=(occasion_date - today).days,
                )
            )
        return UpcomingList(items=items)
