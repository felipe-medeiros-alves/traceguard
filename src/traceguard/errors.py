class AgentVisibleError(Exception):
    """Raised when an agent attempts a forbidden or out-of-scope action."""


class LLMError(Exception):
    """Raised when the optional LLM backend is unavailable."""
