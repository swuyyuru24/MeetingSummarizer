"""The AI brain of the notetaker.

`extract_insights` runs a single forced-tool-use call against Claude to turn a
raw transcript into structured meeting notes (summary, action items, decisions,
topics, follow-ups, speaker talk-time). `answer_question` powers the
"Ask this meeting" Q&A (Fireflies' AskFred-style chat).

We use tool use with a forced `tool_choice` rather than free-form JSON so the
model is constrained to our exact schema and we get a parsed dict back — no
brittle string parsing.
"""

from __future__ import annotations

import anthropic

from app.config import settings

# JSON schema for the structured notes Claude must return.
_INSIGHTS_TOOL = {
    "name": "record_meeting_notes",
    "description": "Record the structured notes extracted from a meeting transcript.",
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "A short, descriptive title for the meeting (5-8 words).",
            },
            "summary": {
                "type": "string",
                "description": "A concise paragraph summarizing what was discussed.",
            },
            "action_items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "assignee": {
                            "type": "string",
                            "description": "Who is responsible, or 'Unassigned'.",
                        },
                        "description": {"type": "string"},
                        "deadline": {
                            "type": "string",
                            "description": "Due date/time if mentioned, else empty.",
                        },
                    },
                    "required": ["description"],
                },
            },
            "decisions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "decided_by": {"type": "string"},
                    },
                    "required": ["description"],
                },
            },
            "topics": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "summary": {"type": "string"},
                    },
                    "required": ["name"],
                },
            },
            "follow_ups": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "owner": {"type": "string"},
                    },
                    "required": ["description"],
                },
            },
            "participants": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "speaking_time": {
                            "type": "string",
                            "description": "Rough share of talk time, e.g. '~40%' or 'high'.",
                        },
                    },
                    "required": ["name"],
                },
            },
        },
        "required": ["title", "summary", "action_items", "decisions", "topics"],
    },
}

_SYSTEM = (
    "You are an expert meeting analyst, like Fireflies.ai. You read a raw "
    "meeting transcript and extract clear, structured notes. Be accurate and "
    "concise; never invent facts that aren't supported by the transcript. If a "
    "category has nothing, return an empty list. Estimate speaker talk-time "
    "from how much each person speaks."
)


def _client() -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set — required to generate meeting notes."
        )
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def extract_insights(transcript: str) -> dict:
    """Run Claude over a transcript and return the structured notes as a dict."""
    transcript = (transcript or "").strip()
    if not transcript:
        raise ValueError("Cannot extract notes from an empty transcript.")

    client = _client()
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=4096,
        system=_SYSTEM,
        tools=[_INSIGHTS_TOOL],
        tool_choice={"type": "tool", "name": "record_meeting_notes"},
        messages=[
            {
                "role": "user",
                "content": (
                    "Extract structured notes from this meeting transcript:\n\n"
                    f"{transcript}"
                ),
            }
        ],
    )

    if response.stop_reason == "refusal":
        raise RuntimeError("The model declined to process this transcript.")

    for block in response.content:
        if block.type == "tool_use" and block.name == "record_meeting_notes":
            return block.input  # already a parsed dict

    raise RuntimeError("Model did not return structured notes.")


def answer_question(transcript: str, summary: str | None, question: str) -> str:
    """Answer a question about a meeting using its transcript as context."""
    client = _client()
    context = transcript or summary or ""
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=(
            "You answer questions about a single meeting using only the "
            "provided transcript. If the answer isn't in the transcript, say so."
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"Meeting transcript:\n\n{context}\n\n"
                    f"Question: {question}"
                ),
            }
        ],
    )
    return "".join(b.text for b in response.content if b.type == "text").strip()
