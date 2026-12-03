"""Provider-agnostic LLM layer for The Six (Seven) agents package.

One interface, five real providers, one mock. The buyer picks a provider
with LLM_PROVIDER, supplies that provider's API key, and (optionally) a
model with LLM_MODEL. No provider SDK is required — plain urllib HTTP.

Providers and their environment variables:
    openai     OPENAI_API_KEY        default model: gpt-4o-mini
    anthropic  ANTHROPIC_API_KEY     default model: claude-sonnet-4-5
    meta       META_API_KEY (or MODEL_API_KEY)  default model: llama-4-maverick
    grok       XAI_API_KEY           default model: grok-4
    gemini     GEMINI_API_KEY (or GOOGLE_API_KEY)  default model: gemini-2.5-flash-lite
    mock       (no key)              canned, schema-valid output for tests/demos

Selecting a provider whose key is missing raises ProviderSetupError with a
plain-English fix, never a stack trace.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
import urllib.error


class ProviderSetupError(RuntimeError):
    """Raised when a provider is selected but not configured."""


class LLMProvider:
    """Single interface every provider implements."""

    name = "base"
    env_vars: tuple = ()
    default_model = ""

    def __init__(self, model: str | None = None, api_key: str | None = None):
        self.api_key = api_key or self._find_key()
        if not self.api_key:
            wanted = " or ".join(self.env_vars) or "(none)"
            raise ProviderSetupError(
                f"The '{self.name}' provider is selected but no API key was found. "
                f"Set {wanted} in your .env file (see .env.example), or choose a "
                f"different provider with LLM_PROVIDER. Example: "
                f"LLM_PROVIDER={self.name} and {self.env_vars[0] if self.env_vars else 'YOUR_KEY'}=your-key-here"
            )
        self.model = model or os.environ.get("LLM_MODEL") or self.default_model

    def _find_key(self):
        for var in self.env_vars:
            val = os.environ.get(var)
            if val:
                return val
        return None

    # -- interface ---------------------------------------------------------
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Single-shot completion. Returns raw text."""
        raise NotImplementedError

    def chat(self, messages: list[dict]) -> str:
        """Multi-turn chat. messages = [{'role': 'system'|'user'|'assistant', 'content': str}]"""
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        convo = [m for m in messages if m["role"] != "system"]
        if not convo:
            return self.generate(system, "")
        last_user = convo[-1]["content"]
        history = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in convo[:-1]
        )
        prompt = (f"Conversation so far:\n{history}\n\n{last_user}" if history else last_user)
        return self.generate(system, prompt)

    def chat_stream(self, messages: list[dict]):
        """Streaming equivalent — yields the chat reply in word chunks.

        The HTTP providers below are non-streaming, so this yields the full
        reply chunked; swap in a true streaming transport per provider if
        needed without changing callers.
        """
        text = self.chat(messages)
        for chunk in re.findall(r"\S+\s*", text):
            yield chunk

    # -- shared HTTP helper --------------------------------------------------
    def _post_json(self, url: str, payload: dict, headers: dict, timeout: int = 120) -> dict:
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", **headers}, method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            raise ProviderSetupError(
                f"The {self.name} API returned HTTP {e.code}. Check your API key "
                f"and model name (LLM_MODEL={self.model}). Provider said: {body}"
            ) from None
        except urllib.error.URLError as e:
            raise ProviderSetupError(
                f"Could not reach the {self.name} API ({e.reason}). "
                f"Check your internet connection and try again."
            ) from None


class _OpenAICompatible(LLMProvider):
    """Shared transport for OpenAI-style /chat/completions APIs."""
    base_url = ""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        data = self._post_json(
            f"{self.base_url}/chat/completions",
            {"model": self.model,
             "messages": [{"role": "system", "content": system_prompt},
                          {"role": "user", "content": user_prompt}]},
            {"Authorization": f"Bearer {self.api_key}"},
        )
        return data["choices"][0]["message"]["content"]


class OpenAIProvider(_OpenAICompatible):
    name = "openai"; env_vars = ("OPENAI_API_KEY",)
    default_model = "gpt-4o-mini"; base_url = "https://api.openai.com/v1"


class GrokProvider(_OpenAICompatible):
    name = "grok"; env_vars = ("XAI_API_KEY",)
    default_model = "grok-4"; base_url = "https://api.x.ai/v1"


class MetaProvider(_OpenAICompatible):
    name = "meta"; env_vars = ("META_API_KEY", "MODEL_API_KEY")
    default_model = "llama-4-maverick"; base_url = "https://api.meta.ai/v1"


class AnthropicProvider(LLMProvider):
    name = "anthropic"; env_vars = ("ANTHROPIC_API_KEY",)
    default_model = "claude-sonnet-4-5"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        data = self._post_json(
            "https://api.anthropic.com/v1/messages",
            {"model": self.model, "max_tokens": 4096, "system": system_prompt,
             "messages": [{"role": "user", "content": user_prompt}]},
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
        )
        return "".join(b.get("text", "") for b in data.get("content", []))


class GeminiProvider(LLMProvider):
    name = "gemini"; env_vars = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
    default_model = "gemini-2.5-flash-lite"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent?key={self.api_key}")
        data = self._post_json(
            url,
            {"systemInstruction": {"parts": [{"text": system_prompt}]},
             "contents": [{"parts": [{"text": user_prompt}]}]},
            {},
        )
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts)


# --------------------------------------------------------------------------
# Mock provider: no key, no network. Builds a schema-valid sample document
# from the schema embedded in the prompt by BaseAgent, so the full
# generate -> parse -> validate pipeline can be tested offline.
# --------------------------------------------------------------------------
def _sample_from_schema(schema: dict):
    t = schema.get("type", "object")
    if "enum" in schema:
        return schema["enum"][0]
    if t == "string":
        return "Mock content"
    if t in ("number", "integer"):
        return 1
    if t == "boolean":
        return True
    if t == "array":
        count = max(1, int(schema.get("minItems", 1)))
        return [_sample_from_schema(schema.get("items", {"type": "string"}))
                for _ in range(count)]
    if t == "object":
        props = schema.get("properties", {})
        return {k: _sample_from_schema(v) for k, v in props.items()}
    return "Mock content"


class MockProvider(LLMProvider):
    name = "mock"; env_vars = (); default_model = "mock-1"

    def __init__(self, model=None, api_key=None):
        self.model = model or "mock-1"
        self.api_key = "mock"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        m = re.search(r"SCHEMA_JSON_START\s*(\{.*?\})\s*SCHEMA_JSON_END",
                      user_prompt, re.DOTALL)
        if m:
            try:
                schema = json.loads(m.group(1))
                return json.dumps(_sample_from_schema(schema))
            except json.JSONDecodeError:
                pass
        return "Mock response: no schema was supplied, so here is a plain-text answer."


PROVIDERS = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "claude": AnthropicProvider,      # alias
    "meta": MetaProvider,
    "grok": GrokProvider,
    "xai": GrokProvider,              # alias
    "gemini": GeminiProvider,
    "google": GeminiProvider,         # alias
    "mock": MockProvider,
}


def get_provider(name: str | None = None, model: str | None = None) -> LLMProvider:
    """Select a provider by name, else LLM_PROVIDER env, else 'openai'."""
    chosen = (name or os.environ.get("LLM_PROVIDER") or "openai").strip().lower()
    cls = PROVIDERS.get(chosen)
    if cls is None:
        raise ProviderSetupError(
            f"Unknown LLM_PROVIDER '{chosen}'. Set LLM_PROVIDER to one of: "
            f"openai, anthropic, meta, grok, gemini (or mock for offline tests)."
        )
    return cls(model=model)
