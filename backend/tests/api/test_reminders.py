from datetime import UTC, datetime, timedelta

from httpx import AsyncClient

from tests.api.conftest import Headers, create_chat

TODAY = datetime.now(UTC).date()


def days(n: int) -> str:
    return (TODAY + timedelta(days=n)).isoformat()


async def test_upcoming_lists_the_users_next_occasions_soonest_first(
    database_client: AsyncClient, alice: Headers, bob: Headers
) -> None:
    later = await create_chat(
        database_client, alice, occasion="anniversary", occasion_date=days(30)
    )
    soon = await create_chat(database_client, alice, occasion="birthday", occasion_date=days(3))
    await create_chat(database_client, alice, occasion="wedding", occasion_date=days(-1))
    await create_chat(database_client, alice, occasion="graduation", occasion_date=days(90))
    await create_chat(database_client, alice)
    await create_chat(database_client, bob, occasion="birthday", occasion_date=days(5))

    response = await database_client.get("/api/v1/reminders/upcoming", headers=alice)

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["chat_id"] for item in items] == [soon["id"], later["id"]]
    assert items[0] == {
        "chat_id": soon["id"],
        "title": soon["title"],
        "occasion": "birthday",
        "occasion_date": days(3),
        "order_by": days(0),
        "days_until": 3,
    }
    assert items[1]["order_by"] == days(23)
    assert items[1]["days_until"] == 30


async def test_upcoming_needs_sign_in(database_client: AsyncClient) -> None:
    response = await database_client.get("/api/v1/reminders/upcoming")
    assert response.status_code == 401
