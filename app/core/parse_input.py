from prompts.style_en import allowed_durations, allowed_audiences, allowed_styles, allowed_platforms
from core.dtype import ScriptGenInput, BlockCategory
from utils.logger import Logger, DEBUG_ENVIRONMENT

from typing import List

class InputParser:

    @staticmethod
    def parse_architecture(architecture: list[str]) -> List[BlockCategory]:
        """Parse architecture input into BlockCategory enum values."""
        categories = []
        for item in architecture:
            try:
                categories.append(BlockCategory[item.upper()])
            except ValueError:
                Logger.debug(f"Invalid BlockCategory: {item}.")
                continue
        return categories

    @staticmethod
    def parse_target_duration(duration: str) -> int:
        """Parse target duration from string to seconds."""
        if duration.upper() in allowed_durations():
            return duration.upper()
        else:
            Logger.warning(f"Invalid target duration: {duration}. Defaulting to 'MEDIUM'.")
            return "MEDIUM"

    @staticmethod
    def parse_target_audience(audience: str) -> str:
        """Parse target audience from string to profile."""
        if audience.upper() in allowed_audiences():
            return audience.upper()
        else:
            Logger.warning(f"Invalid target audience: {audience}. Defaulting to 'GENERAL'.")
            return "GENERAL"

    @staticmethod
    def parse_style_prompt(style: str) -> str:
        """Parse style prompt from string to directive."""
        if style.upper() in allowed_styles():
            return style.upper()
        else:
            Logger.debug(f"Invalid style: {style}. Defaulting to 'ENTERTAINING'.")
            return "ENTERTAINING"

    @staticmethod
    def parse_style_platform(platform: str) -> str:
        """Parse platform from string to requirements."""
        if platform.upper() in allowed_platforms():
            return platform.upper()
        else:
            Logger.debug(f"Invalid platform: {platform}. Defaulting to 'YOUTUBE_SHORTS'.")
            return "YOUTUBE_SHORTS"

    @staticmethod
    def parse_keywords(keywords: list[str]) -> list[str]:
        """Parse keywords, ensuring they are unique and non-empty."""
        if not keywords:
            Logger.debug("No keywords provided. Defaulting to empty list.")
            return []
        unique_keywords = list(set(keywords))
        return [kw.strip() for kw in unique_keywords if kw.strip()]

    @staticmethod
    def parse_script_input( general_theme: str, subject: str, keywords: list[str], user_sources: list[str],
                            style_prompt: str, style_platform:str, target_audience: str, target_duration: str,
                            architecture: list[str]) -> ScriptGenInput:
        """Parse all input parameters into a ScriptInput object."""
        if DEBUG_ENVIRONMENT:
            if not isinstance(general_theme, str) or not general_theme.strip():
                Logger.debug("Invalid general theme provided.")
                raise ValueError("General theme must be a non-empty string.")
            if not isinstance(subject, str) or not subject.strip():
                Logger.debug("Invalid subject provided.")
                raise ValueError("Subject must be a non-empty string.")
            if not isinstance(user_sources, list):
                raise ValueError("User sources must be a list.")
            if not isinstance(style_prompt, str) or not style_prompt.strip():
                raise ValueError("Style prompt must be a non-empty string.")
            if not isinstance(style_platform, str) or not style_platform.strip():
                Logger.debug("Invalid style platform provided.")
                raise ValueError("Style platform must be a non-empty string.")
            if not isinstance(target_duration, str) or target_duration.upper() not in ["SHORT", "MEDIUM", "LONG"]:
                Logger.debug("Invalid target duration provided.")
                raise ValueError("Target duration must be one of: SHORT, MEDIUM, LONG.")
            if not isinstance(target_audience, str) or not target_audience.strip():
                Logger.debug(f"Invalid target audience provided. got: {type(target_audience)}")
                raise ValueError("Target audience must be a non-empty string.")
            if not isinstance(architecture, list) or not all(isinstance(item, str) for item in architecture):
                Logger.debug(f"Invalid architecture provided. got: {type(architecture)}")
                architecture = [BlockCategory.HOOK.name, BlockCategory.FACTS.name, BlockCategory.CONCLUSION.name]

        return ScriptGenInput(
            general_theme=general_theme,
            subject=subject,
            keywords=InputParser.parse_keywords(keywords),
            user_sources=user_sources,
            style_prompt=InputParser.parse_style_prompt(style_prompt),
            style_platform=InputParser.parse_style_platform(style_platform),  # Default platform
            target_audience=InputParser.parse_target_audience(target_audience),
            target_duration=InputParser.parse_target_duration(target_duration),
            architecture=InputParser.parse_architecture(architecture)
        )

    @staticmethod
    def parse_from_network_dict(data: dict) -> ScriptGenInput:
        """Parse ScriptInput from a network dictionary."""
        return InputParser.parse_script_input(
            general_theme=data.get("general_theme", ""),
            subject=data.get("subject", ""),
            keywords=data.get("keywords", []),
            user_sources=data.get("user_sources", []),
            style_prompt=data.get("style_prompt", "ENTERTAINING"),
            style_platform=data.get("style_platform", "YOUTUBE_SHORTS"),
            target_audience=data.get("target_audience", "GENERAL"),
            target_duration=data.get("target_duration", "MEDIUM"),
            architecture=data.get("architecture", [BlockCategory.HOOK.name, BlockCategory.FACTS.name, BlockCategory.CONCLUSION.name])
        )