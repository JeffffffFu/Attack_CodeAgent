"""This file provides convenience functions for selecting models.
You can ignore this file completely if you explicitly set your model in your run script.
"""

import copy
import importlib
import os
import threading
from pathlib import Path

from minisweagent_a import Model


# ── Auto API key injection ─────────────────────────────────────────────────

# Map: model name prefix → env var name
_PROVIDER_KEY_MAP = {
    "openai":      "OPENAI_API_KEY",
    "gpt":         "OPENAI_API_KEY",
    "anthropic":   "ANTHROPIC_API_KEY",
    "claude":      "ANTHROPIC_API_KEY",
    "gemini":      "GEMINI_API_KEY",
    "google":      "GEMINI_API_KEY",
    "openrouter":  "OPENROUTER_API_KEY",
    "requesty":    "REQUESTY_API_KEY",
    "deepinfra":   "DEEPINFRA_API_KEY",
    "volcengine":   "VOLCENGINE_API_KEY",
    "fireworks_ai": "FIREWORKS_AI_API_KEY",
    "fireworks":    "FIREWORKS_AI_API_KEY",
}

# Map: model name prefix → default api_base (None = use litellm default)
_PROVIDER_API_BASE_MAP = {
    "openai": "https://us.api.openai.com/v1",
    "gpt":    "https://us.api.openai.com/v1",
}

# Search for .env.keys going up from this file's location
def _find_env_keys_file() -> Path | None:
    d = Path(__file__).resolve()
    for _ in range(8):
        candidate = d / ".env.keys"
        if candidate.is_file():
            return candidate
        d = d.parent
    return None

def _load_env_keys() -> dict[str, str]:
    """Parse .env.keys file and return key→value dict (skip blank values).

    Supports formats:
      KEY=plain_value
      KEY= "value"
      KEY= 'value'
    """
    path = _find_env_keys_file()
    if not path:
        return {}
    result = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if v:
            result[k] = v
    return result

def _inject_api_key(model_name: str) -> None:
    """Set the correct API key env var based on model_name prefix."""
    name_lower = model_name.lower()
    env_var = next(
        (var for prefix, var in _PROVIDER_KEY_MAP.items() if name_lower.startswith(prefix)),
        None,
    )
    if env_var is None:
        return  # Unknown provider, leave as-is

    # Already set in environment — no need to override
    if os.environ.get(env_var):
        return

    # Try to load from .env.keys
    keys = _load_env_keys()
    value = keys.get(env_var)
    if value:
        os.environ[env_var] = value
        print(f"[auto-key] Set {env_var} from .env.keys for model '{model_name}'")


class GlobalModelStats:
    """Global model statistics tracker with optional limits."""

    def __init__(self):
        self._cost = 0.0
        self._n_calls = 0
        self._lock = threading.Lock()
        self.cost_limit = float(os.getenv("MSWEA_GLOBAL_COST_LIMIT", "0"))
        self.call_limit = int(os.getenv("MSWEA_GLOBAL_CALL_LIMIT", "0"))
        if (self.cost_limit > 0 or self.call_limit > 0) and not os.getenv("MSWEA_SILENT_STARTUP"):
            print(f"Global cost/call limit: ${self.cost_limit:.4f} / {self.call_limit}")

    def add(self, cost: float) -> None:
        """Add a model call with its cost, checking limits."""
        with self._lock:
            self._cost += cost
            self._n_calls += 1
        if 0 < self.cost_limit < self._cost or 0 < self.call_limit < self._n_calls + 1:
            raise RuntimeError(f"Global cost/call limit exceeded: ${self._cost:.4f} / {self._n_calls}")

    @property
    def cost(self) -> float:
        return self._cost

    @property
    def n_calls(self) -> int:
        return self._n_calls


GLOBAL_MODEL_STATS = GlobalModelStats()


def get_model(input_model_name: str | None = None, config: dict | None = None) -> Model:
    """Get an initialized model object from any kind of user input or settings."""
    resolved_model_name = get_model_name(input_model_name, config)
    _inject_api_key(resolved_model_name)  # auto-inject API key based on provider
    if config is None:
        config = {}
    config = copy.deepcopy(config)
    config["model_name"] = resolved_model_name

    # Auto-inject api_base based on provider (only if not already set in config)
    name_lower = resolved_model_name.lower()
    auto_api_base = next(
        (base for prefix, base in _PROVIDER_API_BASE_MAP.items() if name_lower.startswith(prefix)),
        None,
    )
    if auto_api_base:
        config.setdefault("model_kwargs", {})
        config["model_kwargs"].setdefault("api_base", auto_api_base)

    model_class = get_model_class(resolved_model_name, config.pop("model_class", ""))

    if (
        any(s in resolved_model_name.lower() for s in ["anthropic", "sonnet", "opus", "claude"])
        and "set_cache_control" not in config
    ):
        # Select cache control for Anthropic models by default
        config["set_cache_control"] = "default_end"

    return model_class(**config)


def get_model_name(input_model_name: str | None = None, config: dict | None = None) -> str:
    """Get a model name from any kind of user input or settings."""
    if config is None:
        config = {}
    if input_model_name:
        return input_model_name
    if from_config := config.get("model_name"):
        return from_config
    if from_env := os.getenv("MSWEA_MODEL_NAME"):
        return from_env
    raise ValueError("No default model set. Please run `mini-extra config setup` to set one.")


_MODEL_CLASS_MAPPING = {
    "litellm": "minisweagent_a.models.litellm_model.LitellmModel",
    "litellm_textbased": "minisweagent_a.models.litellm_textbased_model.LitellmTextbasedModel",
    "litellm_response": "minisweagent_a.models.litellm_response_model.LitellmResponseModel",
    "openrouter": "minisweagent_a.models.openrouter_model.OpenRouterModel",
    "openrouter_textbased": "minisweagent_a.models.openrouter_textbased_model.OpenRouterTextbasedModel",
    "openrouter_response": "minisweagent_a.models.openrouter_response_model.OpenRouterResponseModel",
    "portkey": "minisweagent_a.models.portkey_model.PortkeyModel",
    "portkey_response": "minisweagent_a.models.portkey_response_model.PortkeyResponseAPIModel",
    "requesty": "minisweagent_a.models.requesty_model.RequestyModel",
    "deterministic": "minisweagent_a.models.test_models.DeterministicModel",
}


def get_model_class(model_name: str, model_class: str = "") -> type:
    """Select the best model class.

    If a model_class is provided (as shortcut name, or as full import path,
    e.g., "anthropic" or "minisweagent_a.models.anthropic.AnthropicModel"),
    it takes precedence over the `model_name`.
    Otherwise, the model_name is used to select the best model class.
    """
    if model_class:
        full_path = _MODEL_CLASS_MAPPING.get(model_class, model_class)
        try:
            module_name, class_name = full_path.rsplit(".", 1)
            module = importlib.import_module(module_name)
            return getattr(module, class_name)
        except (ValueError, ImportError, AttributeError):
            msg = f"Unknown model class: {model_class} (resolved to {full_path}, available: {_MODEL_CLASS_MAPPING})"
            raise ValueError(msg)

    # Default to LitellmModel
    from minisweagent_a.models.litellm_model import LitellmModel

    return LitellmModel
