"""Real offline Pydantic AI Conversation round trip, with no model requests."""

import json

from pydantic import ValidationError
from pydantic_ai import ConversationTypeAdapter
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.usage import UsageLimits


def load(saved):
    return ConversationTypeAdapter.validate_json(json.dumps(saved))


def prepare(seed):
    try:
        return json.loads(ConversationTypeAdapter.dump_json(load(seed)))
    except ValidationError:
        return None


def observe(saved):
    try:
        conversation = load(saved)
    except ValidationError:
        return None
    blocked = False
    try:
        UsageLimits(total_tokens_limit=20).check_before_request(conversation.usage)
    except UsageLimitExceeded:
        blocked = True
    return {
        "conversation": conversation.conversation_id,
        "total": conversation.usage.total_tokens,
        "blocked": blocked,
    }


retry = prepare
