from fastapi import APIRouter

from giftai.auth.dependencies import CurrentUser
from giftai.reminders.dependencies import ReminderServiceDep
from giftai.reminders.schemas import UpcomingList

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.get(
    "/upcoming",
    summary="Occasions in the next 60 days from the user's chats, soonest first",
)
async def list_upcoming(user: CurrentUser, service: ReminderServiceDep) -> UpcomingList:
    return await service.upcoming(user)
