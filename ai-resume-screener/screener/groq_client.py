"""Calls Groq and returns a checked Pydantic object.

Order of attempts: main model, main model again (only if the answer was
unusable), then the fallback model."""

import logging
from typing import TypeVar

import groq
from pydantic import BaseModel, ValidationError

from . import settings
from .errors import ScreenerError

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class BadAnswer(Exception):
    pass


class GroqLLM:
    def __init__(self, api_key: str, client=None):
        self.client = client or groq.Groq(api_key=api_key)

    def ask(self, system: str, user: str, schema: type[T]) -> T:
        last_error: Exception | None = None
        for model in (settings.PRIMARY_MODEL, settings.FALLBACK_MODEL):
            for _attempt in range(2):
                try:
                    return self._call(model, system, user, schema)
                except (groq.AuthenticationError, groq.PermissionDeniedError) as exc:
                    raise ScreenerError("Groq rejected the API key.", status=500) from exc
                except (BadAnswer, ValidationError, groq.BadRequestError) as exc:
                    last_error = exc  # unusable answer: try the same model once more
                    log.warning("%s gave an unusable answer: %s", model, type(exc).__name__)
                except groq.APIError as exc:
                    last_error = exc  # limit, outage, network: go to the next model
                    log.warning("%s failed: %s", model, type(exc).__name__)
                    break

        if isinstance(last_error, groq.RateLimitError):
            raise ScreenerError(
                "The free usage limit is reached. Please try again later.", status=429
            )
        raise ScreenerError(
            "The check did not finish. Please try again.", status=502
        )

    def _call(self, model: str, system: str, user: str, schema: type[T]) -> T:
        response = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": schema.model_json_schema(),
                },
            },
            temperature=0,
            reasoning_effort="low",
            max_completion_tokens=settings.MAX_OUTPUT_TOKENS,
        )
        choice = response.choices[0]
        if choice.finish_reason == "length" or not choice.message.content:
            raise BadAnswer("answer was empty or cut off")
        return schema.model_validate_json(choice.message.content)
