"""What the prompts tell the LLM about who the recipient is."""

import pytest

from giftai.agent.profile import GiftProfile
from giftai.agent.prompts import describe_relationship
from giftai.cards.prompts import card_prompt
from giftai.cards.schemas import CardTone
from giftai.gifting import Occasion, Relationship


@pytest.mark.parametrize("relationship", [r for r in Relationship if r is not Relationship.OTHER])
def test_every_relationship_reads_one_way_only(relationship: Relationship) -> None:
    sentence = describe_relationship(relationship)

    assert sentence is not None
    assert sentence.startswith("The recipient is the giver's ")


def test_unknown_relationships_say_nothing() -> None:
    assert describe_relationship(None) is None
    assert describe_relationship(Relationship.OTHER) is None


def test_a_grandparent_is_written_to_by_their_grandchild() -> None:
    assert describe_relationship(Relationship.GRANDPARENT) == (
        "The recipient is the giver's grandparent; the giver is their grandchild."
    )


def test_the_card_note_knows_who_it_is_for_and_what_they_are_called() -> None:
    profile = GiftProfile(
        relationship=Relationship.GRANDPARENT,
        addressed_as="Grandpa",
        occasion=Occasion.BIRTHDAY,
        interests=["puffer jackets"],
    )

    prompt = card_prompt(profile, "Wool beanie", CardTone.WARM)

    assert "- what the giver calls them: Grandpa" in prompt
    assert "the giver is their grandchild" in prompt
    assert "Never guess a name, title or gender" in prompt
    assert "only if this gift clearly relates to it" in prompt
