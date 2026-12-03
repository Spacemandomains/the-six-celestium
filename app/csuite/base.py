"""Shared agent base for The Six (Seven).

Every role — the original CPO and the six new executives — runs through
this one class, mirroring the original CPO agent's methods:
    generate(doc_type, context)  -> validated document dict
    challenge(document)          -> clarity score + pointed questions
    chat(messages) / chat_stream(messages)
    analyze_metrics(metrics)     -> insights dict

Validation uses the `jsonschema` package when it is installed; otherwise a
small built-in validator covers the subset of JSON Schema this package
ships (type / required / properties / items / enum / minItems / minLength).
"""
from __future__ import annotations

import json
from pathlib import Path

from .providers import LLMProvider, MockProvider, get_provider
from .registry import AGENT_REGISTRY, AgentInfo

# In the beta app this package lives at app/csuite/, and the role assets
# (prompts/<role>/, schemas/<role>/) live at the repository root.
PACKAGE_ROOT = Path(__file__).resolve().parents[2]

try:
    import jsonschema as _jsonschema
except ImportError:  # pragma: no cover
    _jsonschema = None


class AgentValidationError(RuntimeError):
    """The model returned output that failed schema validation."""


def _fallback_validate(instance, schema, path="$"):
    """Minimal JSON Schema validator (stdlib only). Returns list of errors."""
    errors = []
    t = schema.get("type")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} not in enum {schema['enum']}")
    if t == "object":
        if not isinstance(instance, dict):
            return [f"{path}: expected object"]
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required field '{req}'")
        for key, sub in schema.get("properties", {}).items():
            if key in instance:
                errors += _fallback_validate(instance[key], sub, f"{path}.{key}")
    elif t == "array":
        if not isinstance(instance, list):
            return [f"{path}: expected array"]
        if len(instance) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if "items" in schema:
            for i, item in enumerate(instance):
                errors += _fallback_validate(item, schema["items"], f"{path}[{i}]")
    elif t == "string":
        if not isinstance(instance, str):
            return [f"{path}: expected string"]
        if len(instance) < schema.get("minLength", 0):
            errors.append(f"{path}: string too short")
    elif t in ("number", "integer"):
        if not isinstance(instance, (int, float)) or isinstance(instance, bool):
            return [f"{path}: expected number"]
    elif t == "boolean":
        if not isinstance(instance, bool):
            return [f"{path}: expected boolean"]
    return errors


def validate(instance, schema) -> list:
    """Return a list of validation error strings ([] means valid)."""
    if _jsonschema is not None:
        validator = _jsonschema.Draft202012Validator(schema)
        return [f"{'/'.join(str(p) for p in e.absolute_path) or '$'}: {e.message}"
                for e in validator.iter_errors(instance)]
    return _fallback_validate(instance, schema)


CHALLENGE_SCHEMA = {
    "type": "object",
    "required": ["clarity_score", "questions", "biggest_risk", "recommendations"],
    "properties": {
        "clarity_score": {"type": "number", "minimum": 1, "maximum": 10},
        "questions": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 5},
        "biggest_risk": {"type": "string", "minLength": 1},
        "recommendations": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    },
}

METRICS_SCHEMA = {
    "type": "object",
    "required": ["insights", "concerns", "recommendations"],
    "properties": {
        "insights": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        "concerns": {"type": "array", "items": {"type": "string"}},
        "recommendations": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    },
}


def _extract_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise AgentValidationError(
            "The model did not return JSON. Raw reply began: " + text[:200])
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise AgentValidationError(f"The model returned invalid JSON: {e}") from None


class BaseAgent:
    """One class, seven executives — behaviour comes from prompts + schemas."""

    def __init__(self, role_id: str, provider: LLMProvider | None = None,
                 root: Path | None = None):
        if role_id not in AGENT_REGISTRY:
            raise ValueError(
                f"Unknown role '{role_id}'. Roles: {', '.join(AGENT_REGISTRY)}")
        self.info: AgentInfo = AGENT_REGISTRY[role_id]
        self.role_id = role_id
        self.provider = provider or get_provider()
        self.root = Path(root) if root else PACKAGE_ROOT
        self.system_prompt = self._read(self.info.system_prompt_path)
        self.policies = self._read(self.info.policies_path)
        self._full_system = f"{self.system_prompt}\n\n{self.policies}"

    # -- loading ------------------------------------------------------------
    def _read(self, rel: str) -> str:
        path = self.root / rel
        if not path.exists():
            raise FileNotFoundError(f"Agent asset missing: {rel}")
        return path.read_text(encoding="utf-8")

    def load_schema(self, doc_type: str) -> dict:
        if doc_type not in self.info.doc_types:
            raise ValueError(
                f"{self.role_id} does not produce '{doc_type}'. "
                f"Its document types: {', '.join(self.info.doc_types)}")
        return json.loads(self._read(self.info.schema_path(doc_type)))

    # -- CPO-mirroring methods ------------------------------------------------
    def generate(self, doc_type: str, context: dict | None = None) -> dict:
        """Generate a document of doc_type from founder context; schema-validated."""
        schema = self.load_schema(doc_type)
        user_prompt = (
            f"Generate a '{doc_type}' document for the founder.\n\n"
            f"Founder context (JSON):\n{json.dumps(context or {}, indent=2)}\n\n"
            f"Return ONLY a JSON object matching this schema — no markdown, "
            f"no commentary:\nSCHEMA_JSON_START\n{json.dumps(schema)}\nSCHEMA_JSON_END"
        )
        raw = self.provider.generate(self._full_system, user_prompt)
        doc = _extract_json(raw)
        errors = validate(doc, schema)
        if errors:
            raise AgentValidationError(
                f"Generated '{doc_type}' failed validation: " + "; ".join(errors))
        doc.setdefault("_agent", self.role_id)
        doc.setdefault("_doc_type", doc_type)
        return doc

    def challenge(self, document: dict) -> dict:
        """Executive Challenge Mode: clarity score 1-10, 3-5 pointed questions."""
        user_prompt = (
            "Challenge the following document as this executive. Score its "
            "clarity 1-10, ask 3-5 pointed questions the founder must answer, "
            "name the biggest risk, and give concrete recommendations.\n\n"
            f"Document (JSON):\n{json.dumps(document, indent=2)}\n\n"
            f"Return ONLY JSON matching this schema:\nSCHEMA_JSON_START\n"
            f"{json.dumps(CHALLENGE_SCHEMA)}\nSCHEMA_JSON_END"
        )
        raw = self.provider.generate(self._full_system, user_prompt)
        result = _extract_json(raw)
        errors = validate(result, CHALLENGE_SCHEMA)
        if errors:
            raise AgentValidationError("Challenge output failed validation: "
                                       + "; ".join(errors))
        return result

    def analyze_metrics(self, metrics: dict) -> dict:
        """Read metrics snapshots and return insights / concerns / recommendations."""
        user_prompt = (
            "Analyse these metrics from your executive seat. Return ONLY JSON "
            "matching the schema.\n\n"
            f"Metrics (JSON):\n{json.dumps(metrics, indent=2)}\n\n"
            f"SCHEMA_JSON_START\n{json.dumps(METRICS_SCHEMA)}\nSCHEMA_JSON_END"
        )
        raw = self.provider.generate(self._full_system, user_prompt)
        result = _extract_json(raw)
        errors = validate(result, METRICS_SCHEMA)
        if errors:
            raise AgentValidationError("Metrics analysis failed validation: "
                                       + "; ".join(errors))
        return result

    def chat(self, messages: list[dict]) -> str:
        full = [{"role": "system", "content": self._full_system}] + list(messages)
        return self.provider.chat(full)

    def chat_stream(self, messages: list[dict]):
        full = [{"role": "system", "content": self._full_system}] + list(messages)
        yield from self.provider.chat_stream(full)


def get_agent(role_id: str, provider: LLMProvider | None = None) -> BaseAgent:
    return BaseAgent(role_id, provider=provider)


def mock_agent(role_id: str) -> BaseAgent:
    """Offline agent backed by MockProvider — for demos and tests."""
    return BaseAgent(role_id, provider=MockProvider())
