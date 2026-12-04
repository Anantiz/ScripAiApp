from prompts.style_en import generate_style_prompt_en
from prompts.style_fr import generate_style_prompt_fr

def generate_style_prompt(duration: str = "MEDIUM",
    audience: str = "GENERAL",
    style: str = "ENGAGING",
    platform: str = "TIKTOK",
    tone: str = "INFORMAL",
    language: str = "FR") -> str:
    """
    Generate a style prompt based on the provided parameters.
    Parameters:
        duration (str): Duration of the content (e.g., "SHORT", "MEDIUM", "LONG").
        audience (str): Target audience (e.g., "GENERAL", "TECHNICAL").
        style (str): Style of the content (e.g., "ENGAGING", "INFORMATIVE").
        platform (str): Platform for which the content is intended (e.g., "TIKTOK", "YOUTUBE").
        tone (str): Tone of the content (e.g., "INFORMAL", "FORMAL").
        language (str): Language of the content (e.g., "EN", "FR").
    Returns:
        str: Generated style prompt.
    """
    for param in [duration, audience, style, platform, tone, language]:
        if not isinstance(param, str):
            raise ValueError(f"All parameters must be strings. Invalid type for: {param}")

    if language == "EN":
        return generate_style_prompt_en(duration, audience, style, platform, tone)
    elif language == "FR":
        return generate_style_prompt_fr(duration, audience, style, platform, tone)
    else:
        raise ValueError(f"Unsupported language: {language}")
