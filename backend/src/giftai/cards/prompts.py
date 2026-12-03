"""The card-note instruction. What the user typed reaches the LLM only through the
agent's validated profile, never as free text pasted into the instructions."""

from giftai.agent.profile import GiftProfile
from giftai.cards.schemas import CardTone

_TONES = {
    CardTone.WARM: "warm and friendly",
    CardTone.FUNNY: "light and playful, with a gentle joke that suits them",
    CardTone.HEARTFELT: "sincere and heartfelt",
    CardTone.FORMAL: "polite and professional",
}


def card_prompt(profile: GiftProfile, gift_title: str, tone: CardTone) -> str:
    known = {
        "name": profile.recipient_name,
        "relationship to the giver": profile.relationship.value if profile.relationship else None,
        "occasion": profile.occasion.value.replace("_", " ") if profile.occasion else None,
        "interests": ", ".join(profile.interests) or None,
        "what they are like": profile.personality,
    }
    details = "\n".join(f"- {key}: {value}" for key, value in known.items() if value)
    return f"""You write short notes for gift cards. Write one note the giver can copy into
the card that comes with this gift.

The recipient:
{details or "- nothing more is known"}

The gift: {gift_title[:200]}

Tone: {_TONES[tone]}.

Rules:
- Two to four short sentences, under 60 words.
- Speak from the giver to the recipient, using their name if known.
- You may hint at why the gift suits them, but never mention the price, Amazon or GiftAI.
- No signature, no placeholders like [Name], no hashtags or emoji."""
