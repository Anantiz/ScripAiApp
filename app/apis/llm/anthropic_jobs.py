from __future__ import annotations

import asyncio
import os
import time
import anthropic

from apis.llm.model_types import AnthropicAIModels

from utils.logger import Logger
from utils.rate_limiter import RateLimiter

"""
Anthropic API for llm jobs.
This module is a standalone and not a generic llm job module.
This is because the Anthropic API is quite complex and requires specific handling.
"""

import logging
LOG_FILE_ANTHROPIC = "logs/anthropic_api.log"
# Set up logging
os.makedirs(os.path.dirname(LOG_FILE_ANTHROPIC), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# Create a file handler for the LLM logs
file_handler = logging.FileHandler(LOG_FILE_ANTHROPIC)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

# Create a logger
api_logger = logging.getLogger("anthropic_api")
api_logger.propagate = False
api_logger.addHandler(file_handler)

def register_anthropic_client():
    """
    Registers the API key for the Anthropic API.
    :param api_key: The API
    """
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv())  # Load environment variables from .env file
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable is not set.")
    client = anthropic.Anthropic(
        api_key=api_key,
    )
    return client

# Module-wide rate limiter instance
ANTHROPIC_RATE_LIMITER = RateLimiter(max_calls=5, period=60)
ANTHROPIC_CLIENT = register_anthropic_client()

async def chat_once(prompt: dict, temperature: float=0.7, max_tokens: int=500, model:AnthropicAIModels=AnthropicAIModels.BROKE) -> str:
    """
    Does a single async chat call to the Anthropic API with rate limiting.
    """
    max_retries = 3
    retry_delay = 5
    start = time.time()
    for attempt in range(max_retries):  # Retry up to 3 times
        try:
            async with ANTHROPIC_RATE_LIMITER:
                input_tokens_count = ANTHROPIC_CLIENT.messages.count_tokens(
                    model=model.value,
                    system=prompt['system'],
                    messages=[{"role": "user", "content": prompt['user']}]
                )
                response = ANTHROPIC_CLIENT.messages.create(
                model=model.value,
                system=prompt['system'],
                messages=[{"role": "user", "content": prompt['user']}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            break
        except anthropic.RateLimitError as e:
            if attempt >= max_retries - 1:
                api_logger.error(f"Anthropic RateLimitError: {e}. Max retries reached. Raising exception.")
                raise
            Logger.warning(f"Anthropic RateLimitError: {e}.")
            await asyncio.sleep(retry_delay)
        except anthropic.APIError as e:
            if attempt >= max_retries - 1:
                api_logger.error(f"Anthropic APIError: {e}. Max retries reached. Raising exception.")
                raise
            if e.status_code >= 500:
                Logger.warning(f"Anthropic APIError 500 (servers are overloaded): {e}.")
                await asyncio.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
            else:
                Logger.warning(f"Unknown Anthropic APIError: {e}.")
                await asyncio.sleep(retry_delay)
        except anthropic.APIConnectionError as e:
            api_logger.error(f"Anthropic APIConnectionError: {e}.")
            await asyncio.sleep(retry_delay)
        except Exception as e:
            api_logger.error(f"Error in chat_once: {e}")
            raise

        end = time.time()
        log_message = (
            f"Prompt: {prompt}\n\n"
            f"Response: {response}\n"
            f"Input tokens count: {input_tokens_count}\n"
            f"Delay: {end-start:.3f}s\n"
            f"Model used: {model.value}\n"
        )
        api_logger.info(log_message)
        Logger.info_api(f"Anthropic job: delay: {end-start:.3f}s")
        return response.content[0].text