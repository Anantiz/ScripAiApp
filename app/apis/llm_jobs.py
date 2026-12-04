from __future__ import annotations

from typing import Dict, Any

from apis.llm.model_types import LLMModelsTier, AnthropicAIModels, MistralAIModels, max_tokens_check
from apis.llm.anthropic_jobs import chat_once as anthropic_chat_once
from apis.llm.mistral_jobs import chat_once as mistral_chat_once

from utils.logger import Logger

async def chat_once(
    prompt: Dict[str, str],
    temperature: float = 0.7,
    max_tokens: int = 500,
    model: LLMModelsTier = MistralAIModels.BROKE
) -> Dict[str, Any]:
    """
    Unified chat function that routes to the appropriate LLM based on the model type.

    :param prompt: The prompt dictionary containing 'system' and 'user' keys.
    :param temperature: The temperature for the model response.
    :param max_tokens: The maximum number of tokens for the response.
    :param model: The model type to use for the chat.
    :return: The response from the LLM as a dictionary.
    """
    if not isinstance(prompt, dict):
        raise ValueError("chat_once: Prompt must be a dictionary.")
    else:
        if 'system' not in prompt or 'user' not in prompt:
            raise ValueError("chat_once: Prompt dictionary must contain 'system' and 'user' keys.")
        if not isinstance(prompt['system'], str) or not isinstance(prompt['user'], str):
            raise ValueError("chat_once: 'system' and 'user' values must be strings.")

    max = max_tokens_check(model.value)
    if max != -1: # -1 means no data
        if len(prompt['system']) + len(prompt['user']) > max:
            Logger.warning(
                f"chat_once: Prompt exceeds maximum input tokens for model {model.value}. "
                f"Max: {max}, Current: {len(prompt['system']) + len(prompt['user'])}. "
                f"Cutting off the prompt to fit the model's input limit."
            )
            prompt['user'] = prompt['user'][:max - len(prompt['system'])]

    if isinstance(model, MistralAIModels):
        return await mistral_chat_once(prompt, temperature, max_tokens, model)
    elif isinstance(model, AnthropicAIModels):
        return await anthropic_chat_once(prompt, temperature, max_tokens, model)
    else:
        raise ValueError(f"Unsupported model type: {model}")