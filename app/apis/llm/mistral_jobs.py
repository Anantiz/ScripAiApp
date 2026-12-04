from __future__ import annotations

from apis.llm.model_types import MistralAIModels
import os
try:
    from mistralai import Mistral  # mistralai 1.x
except ImportError:
    from mistralai.client import Mistral  # mistralai >= 2.x
from utils.rate_limiter import RateLimiter
from utils.logger import Logger
import time
import httpx


import logging
LOG_FILE_MISTRAL = "logs/mistral_api.log"
# Set up logging
os.makedirs(os.path.dirname(LOG_FILE_MISTRAL), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# Create a file handler for the LLM logs
file_handler = logging.FileHandler(LOG_FILE_MISTRAL)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

# Create a logger
api_logger = logging.getLogger("mistral_api")
api_logger.propagate = False
api_logger.addHandler(file_handler)

def register_mistral_client(api_key:str=None):
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv())  # Load environment variables from .env file
    Logger.info_api("Authenticating Mistral client... this will take a while")
    if not api_key:
        api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        raise ValueError("MISTRAL_API_KEY is not set")
    client = Mistral(api_key=api_key)
    Logger.info_api("Mistral client authenticated.")
    return client

MISTRAL_RATE_LIMITER = RateLimiter(max_calls=1, period=1.1)
MISTRAL_CLIENT = register_mistral_client()

async def chat_once(prompt:dict, temperature:float=0.7, max_tokens=500, model=MistralAIModels.BROKE):
    max_retries = 3
    retry_delay = 5
    start = time.time()
    for attempt in range(max_retries + 1):
        try:
            async with MISTRAL_RATE_LIMITER:
                response = await MISTRAL_CLIENT.chat.complete_async(
                    model=model.value,
                    messages=[
                        {"role": "system", "content": prompt['system']},
                        {"role": "user", "content": prompt['user']}
                        ],
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                break # No exception, exit retry loop
        except httpx.HTTPStatusError as e:
                    # Handle HTTP status errors (4xx, 5xx)
                    if e.response.status_code == 429:  # Rate limit
                        Logger.warning(f"Rate limited (429), attempt {attempt + 1}/{max_retries + 1}")
                        if attempt < max_retries:
                            await asyncio.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                            continue
                        else:
                            Logger.error("Rate limit exceeded, max retries reached")
                            raise RuntimeError("Rate limit exceeded") from e
                    elif e.response.status_code >= 500:
                        # Handle server errors (5xx)
                        Logger.error(f"Server error {e.response.status_code}, attempt {attempt + 1}/{max_retries + 1}")
                        if attempt < max_retries: # Exponential backoff for server errors
                            await asyncio.sleep(retry_delay * (2 ** attempt))
        except Exception as e:
            Logger.error(f"Mistral chat_once failed: {e}")
            log_message = (
                f"Prompt: {prompt}\n\n"
                f"Exception: {e}\n"
                f"Model used: {model.value}\n"
            )
            api_logger.info(log_message)
            raise RuntimeError("Mistral chat_once failed") from e
    end = time.time()
    log_message = (
        f"Prompt: {prompt}\n\n"
        f"Response: {response}\n"
        f"Delay: {end-start:.3f}s\n"
        f"Model used: {model.value}\n"
    )
    api_logger.info(log_message)
    Logger.info_api(
        f"Mistral job: delay: {end-start:.3f}s\t"
        f"Input Token: {response.usage.prompt_tokens}\t"
        f"Output Token: {response.usage.completion_tokens}"
        )
    return response.choices[0].message.content

if __name__ == "__main__":
    # Example usage
    import asyncio

    async def main():
        prompt = {
            "system": "You are a helpful assistant.",
            "user": "What is the capital of France?"
        }
        response = await chat_once(prompt)
        print(response)

    asyncio.run(main())