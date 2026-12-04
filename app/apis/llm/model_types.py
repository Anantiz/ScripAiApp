from enum import Enum, auto

class LLMModelsTier:
    """
    Not an Enum cuz it can't have subclasses with different values.
    But it serves as a base class for model tiers.
    """
    pass

class MistralAIModels(LLMModelsTier, str, Enum):
    BROKE = "mistral-small-latest"
    CHEAP = "open-mixtral-8x7b"
    PREMIUM_PRO_PLUS_DELUXE_ULTIMATE_EDITION = "mistral-large-latest"

class AnthropicAIModels(LLMModelsTier, str, Enum):
    BROKE = 'claude-3-haiku-20240307'
    CHEAP = 'claude-3-5-haiku-latest'
    PREMIUM_PRO_PLUS_DELUXE_ULTIMATE_EDITION = 'claude-sonnet-4-20250514'

max_input_token_map : dict[str, int] = {
    "mistral-small-latest": 128_000,
    "open-mixtral-8x7b": 128_000,
    "mistral-large-latest": 128_000,
    "magistral-medium-2506": 40_000,
}

def max_tokens_check(model_name: str) -> int:
    return max_input_token_map.get(model_name, -1)