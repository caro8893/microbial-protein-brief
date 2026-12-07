"""One small helper that sends a request to Claude and gets JSON back.

Both the writer and the checker use it. Keeping it in one place means the model
name, the safety settings and the error messages only live here.

Plain-language notes:
  - MODEL is which Claude model answers. Opus 5.5 is Anthropic's default model.
  - A "JSON schema" is a strict form the answer must fill in. It stops the AI from
    replying in free text that our code cannot read.
  - "fallbacks" means: if the model declines a request for safety reasons, the
    service quietly retries it on another model instead of failing.
  - The API key is read from the environment (or Streamlit's secrets), never
    written in the code.
"""

import json

import anthropic

MODEL = "claude-opus-5-5"
BETAS = ["server-side-fallback-2026-07-01"]


class AIError(Exception):
    """Something went wrong talking to Claude. The message is safe to show readers."""


def ask_for_json(system: str, prompt: str, schema: dict, effort: str = "medium",
                 client: anthropic.Anthropic | None = None) -> dict:
    """Send one request and return the answer as a Python dict that matches `schema`."""
    client = client or anthropic.Anthropic()
    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=BETAS,
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": prompt}],
            output_config={
                "effort": effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        )
    except anthropic.AuthenticationError:
        raise AIError("The Claude API key is missing or wrong. Check the app's secrets.")
    except anthropic.RateLimitError:
        raise AIError("Too many requests right now. Please try again in a minute.")
    except anthropic.APIStatusError as e:
        raise AIError(f"Claude returned an error ({e.status_code}). Please try again later.")
    except anthropic.APIConnectionError:
        raise AIError("Could not reach Claude. Check the internet connection.")

    if response.stop_reason == "refusal":
        raise AIError("Claude declined to write this brief.")
    if response.stop_reason == "max_tokens":
        raise AIError("The answer was too long and got cut off.")

    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise AIError("Claude's answer could not be read. Please try again.")
