from typing import Annotated

from fastapi import Depends

from giftai.db.session import SessionDep
from giftai.reminders.service import ReminderService


def get_reminder_service(session: SessionDep) -> ReminderService:
    return ReminderService(session)


ReminderServiceDep = Annotated[ReminderService, Depends(get_reminder_service)]
