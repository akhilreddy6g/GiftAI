"""Card notes for a gift idea: drafted by the (scripted) LLM from what the chat knows."""

from collections.abc import Callable
from typing import Any

from giftai.agent.outputs import TurnAnalysis
from giftai.cards.outputs import CardNote
from giftai.llm.base import LlmMessage
from tests.api.agent_support import AgentClient, new_chat, second_turn, send
from tests.api.conftest import Headers


async def first_pick(agent: AgentClient, headers: Headers) -> dict[str, Any]:
    chat_id = await new_chat(agent, headers)
    agent.model.answers[TurnAnalysis] = second_turn
    turn = await send(agent, headers, chat_id, "Priya loves coffee, $15-30, farewell")
    pick: dict[str, Any] = turn["recommendations"][0]
    return pick


def note(text: str) -> Callable[[str, list[LlmMessage]], CardNote]:
    return lambda _, __: CardNote(text=text)


async def test_a_note_is_written_for_the_gift_and_the_person(
    agent: AgentClient, user: Headers
) -> None:
    pick = await first_pick(agent, user)
    agent.model.answers[CardNote] = note("  Priya, enjoy every slow morning brew!  ")

    response = await agent.client.post(
        f"/api/v1/recommendations/{pick['id']}/card-message",
        json={"tone": "funny"},
        headers=user,
    )

    assert response.status_code == 200, response.text
    assert response.json() == {"text": "Priya, enjoy every slow morning brew!"}
    _, system, _ = agent.model.calls[-1]
    assert "Priya" in system and "coworker" in system and "farewell" in system
    assert pick["product"]["title"][:40] in system
    assert "playful" in system


async def test_notes_count_against_the_daily_replies(agent: AgentClient, user: Headers) -> None:
    # The fixture allows 3 LLM calls a day: one turn, then two notes.
    pick = await first_pick(agent, user)
    agent.model.answers[CardNote] = note("Happy farewell!")
    url = f"/api/v1/recommendations/{pick['id']}/card-message"

    for _ in range(2):
        assert (await agent.client.post(url, json={}, headers=user)).status_code == 200
    capped = await agent.client.post(url, json={}, headers=user)

    assert capped.status_code == 429
    assert "Retry-After" in capped.headers


async def test_only_your_own_gift_ideas_and_known_tones(
    agent: AgentClient, user: Headers, new_user: Callable[[], Headers]
) -> None:
    pick = await first_pick(agent, user)
    url = f"/api/v1/recommendations/{pick['id']}/card-message"

    stranger = await agent.client.post(url, json={"tone": "warm"}, headers=new_user())
    assert stranger.status_code == 404
    odd_tone = await agent.client.post(url, json={"tone": "sarcastic"}, headers=user)
    assert odd_tone.status_code == 422


async def test_a_busy_llm_answers_503_and_uses_nothing(agent: AgentClient, user: Headers) -> None:
    pick = await first_pick(agent, user)
    agent.model.unavailable = True
    url = f"/api/v1/recommendations/{pick['id']}/card-message"

    busy = await agent.client.post(url, json={}, headers=user)
    assert busy.status_code == 503

    agent.model.unavailable = False
    agent.model.answers[CardNote] = note("Happy farewell!")
    assert (await agent.client.post(url, json={}, headers=user)).status_code == 200
