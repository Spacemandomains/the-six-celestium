"""C-Suite agents for The Six (Seven), merged into the beta app.

Seven executive agents for solo / day-one founders: the original CPO
(served by app.cpo_agent.CPOAgent as the default path) plus CFO, CTO,
CMO, COO, CHRO, and CEO, which run through the shared BaseAgent here.

Provider-agnostic: the new roles use whichever LLM the operator
configures via LLM_PROVIDER + that provider's API key (OpenAI,
Anthropic, Meta, Grok/xAI, or Gemini — see providers.py). Role prompts
live in prompts/<role>/ and document schemas in schemas/<role>/ at the
repository root.
"""
from .registry import AGENT_REGISTRY, ALL_ROLES, AgentInfo
from .base import BaseAgent, get_agent, mock_agent, AgentValidationError
from .providers import get_provider, LLMProvider, MockProvider, ProviderSetupError

__all__ = [
    "AGENT_REGISTRY", "ALL_ROLES", "AgentInfo",
    "BaseAgent", "get_agent", "mock_agent", "AgentValidationError",
    "get_provider", "LLMProvider", "MockProvider", "ProviderSetupError",
]
