from core.writing.block import BlockCategory
from core.parse_input import InputParser
from utils.logger import Logger

from core.pipeline.generate import pipeline_generate

import asyncio
import traceback
from datetime import datetime
from typing import List, Optional
from dotenv import find_dotenv, load_dotenv

from dataclasses import dataclass, field

"""
A main script to test the app without a server.
"""

@dataclass
class ScriptGenerationRequest:
    general_theme: str
    subject: str
    keywords: Optional[List[str]] = field(default_factory=list)
    user_sources: Optional[List[str]] = field(default_factory=list)
    style_prompt: Optional[str] = "ENTERTAINING"
    style_platform: Optional[str] = "YOUTUBE_SHORTS"
    target_audience: Optional[str] = "GENERAL"
    target_duration: Optional[str] = "MEDIUM"
    architecture: Optional[List[str]] = None

async def generate_script(
    request_data: ScriptGenerationRequest,
    user_id: str = 88
    ):
    try:
        Logger.info(f"User {user_id} requested script generation")
        script_input = InputParser.parse_script_input(
            general_theme=request_data.general_theme,
            subject=request_data.subject,
            keywords=request_data.keywords or [],
            user_sources=request_data.user_sources or [],
            style_prompt=request_data.style_prompt,
            style_platform=request_data.style_platform,
            target_audience=request_data.target_audience,
            target_duration=request_data.target_duration,
            architecture=request_data.architecture or [BlockCategory.HOOK.name, BlockCategory.FACTS.name, BlockCategory.CONCLUSION.name]
        )
        if not script_input:
            raise ValueError("Invalid script input parameters")

        try:
            Logger.info(f"Starting script generation for user {user_id}")
            script_result = await pipeline_generate(script_input)
        except Exception as e:
            Logger.error(f"Script generation failed for user {user_id}: {str(e)}")
            traceback.print_exc()
            raise RuntimeError("Script generation failed")

        return {
            "success": True,
            "script": script_result,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": user_id
        }

    except ValueError as ve:
        Logger.error(f"Validation error: {str(ve)}")
        Logger.error(f"Traceback: {traceback.format_exc()}")
        raise RuntimeError(f"Validation error: {str(ve)}")
    except Exception as e:
        Logger.error(f"Script generation error: {str(e)}")
        Logger.error(f"Traceback: {traceback.format_exc()}")
        raise RuntimeError("Script generation failed")


async def main():
    load_dotenv(find_dotenv())
    Logger.info("Starting script generation test...")

    request_data = ScriptGenerationRequest(
        general_theme="Technology",
        subject="Piezoelectricity in japan, take electricity from walking",
        keywords=[x.lower() for x in ["PIEZZO", "ELECTRICITY", "walking", "japan", 'Green energy']],
        user_sources=["https://example.com/ai-impact"],
        style_prompt="ENTERTAINING",
        style_platform="YOUTUBE_SHORTS",
        target_audience="GENERAL",
        target_duration="MEDIUM",
    )

    try:
        result = await generate_script(request_data)
        Logger.info(f"Script generation successful: {result}")
    except RuntimeError as e:
        Logger.error(f"Script generation failed: {str(e)}")

if __name__ == "__main__":
    load_dotenv(find_dotenv())
    asyncio.run(main())
