from prompts.style import generate_style_prompt

import json
from enum import Enum, auto
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional, Any, Dict
"""
This module purpose is to bring all light-weight data-structure into single place without dependecy hell.
It Also helps seeing duplicates/inconsitencies
"""

### Material Types and Categories ###
# Material ==> Any source of information that can be used in the pipeline

class MaterialCategory(Enum):
    """Simplified categorization for trust scoring and bias detection."""
    # ===== HIGH TRUST =====
    ACADEMIC_RESEARCH = auto()
    GOVERNMENT_OFFICIAL = auto()
    ESTABLISHED_INSTITUTIONS = auto()
    # ===== MEDIUM TRUST =====
    ESTABLISHED_NEWS = auto()
    EXPERT_CONTENT = auto()
    REFERENCE_SOURCES = auto()
    # ===== VARIABLE TRUST =====
    OPINION_EDITORIAL = auto()
    SOCIAL_MEDIA = auto()
    COMMERCIAL_CONTENT = auto()
    OTHER = auto()

    def __str__(self):
        return str(self.name)

    def get_trust_level(self) -> str:
        high_trust = {self.ACADEMIC_RESEARCH, self.GOVERNMENT_OFFICIAL, self.ESTABLISHED_INSTITUTIONS}
        medium_trust = {self.ESTABLISHED_NEWS, self.EXPERT_CONTENT, self.REFERENCE_SOURCES}
        return "HIGH" if self in high_trust else "MEDIUM" if self in medium_trust else "LOW"

    def is_bias_prone(self) -> bool:
        return self in {self.OPINION_EDITORIAL, self.SOCIAL_MEDIA, self.COMMERCIAL_CONTENT}

class MaterialType(Enum):
    """Extended material types for comprehensive categorization"""
    # Research materials
    SEARCH_RESULT = auto()
    USER_PROVIDED = auto()
    TREND_ANALYSIS = auto()
    COMPETITOR_ANALYSIS = auto()
    # Verification materials
    FACT_CHECK = auto()
    CITATION_SOURCE = auto()
    EXPERT_OPINION = auto()
    # Context materials
    BACKGROUND_INFO = auto()
    RELATED_TOPIC = auto()
    CONTRARIAN_VIEW = auto()

    UNKNOWN = auto()  # Catch-all for unclassified materials

    def __str__(self):
        return str(self.name)

### Writting and Content Generation Types ###

class TakeType(str, Enum):
    """Different types of perspectives/takes that can be generated"""
    CONTRARIAN = "contrarian"             # Challenging mainstream views
    SUPPORTIVE = "supportive"             # Advocating for a specific position
    BALANCED = "balanced"                 # Fair and impartial view
    POSITIVE = "positive"                 # Optimistic and favorable view
    CRITICAL = "critical"                 # Analytical and critical perspective
    NEGATIVE = "negative"                 # Critical and unfavorable view
    PERSONAL = "personal"                 # Personal opinion or anecdote

class BlockCategory(str, Enum):
    HOOK = "hook"
    INTRO = "intro"
    FACTS = "facts_&_development"
    TAKE = "personal_take"
    CONCLUSION = "conclusion"
    OPENING = "opening"

### User Input ###

@dataclass
class ScriptGenInput:
    """Complete user input for script generation pipeline"""
    general_theme: str      # Overarching context that justifies the subject
    subject: str            # Core topic/subject matter
    keywords: List[str]     # Keywords to guide argument and opinion direction
    user_sources: List[str] # URLs or text sources provided by user
    style_prompt: str       # Format style and category guidance for generation
    architecture: List[BlockCategory]
    style_platform: str = "YOUTUBE_SHORTS"  # Default platform for content generation

    # Processed data
    _root_base_prompt: Optional[str] = None
    take_type: Optional[TakeType] = TakeType.BALANCED  # Default take type for content generation


    # Optional metadata
    output_language: str = "FR"
    target_duration: Optional[str] = "MEDIUM"
    target_audience: Optional[str] = "GENERAL"
    brand_voice: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        self._root_base_prompt = generate_style_prompt(
            duration=self.target_duration,
            audience=self.target_audience,
            style=self.style_prompt,
            platform=self.style_platform,  # Default platform, can be parameterized later
            tone=self.brand_voice or "INFORMAL",
            language=self.output_language  # Default language, can be parameterized later
        )

    def __str__(self):
        return json.dumps(self.to_dict(), indent=2)

    def to_dict(self) -> Dict[str, Any]:
        """Convert the input data to a dictionary for easy serialization"""
        return {
            "general_theme": self.general_theme,
            "subject": self.subject,
            "keywords": self.keywords,
            "user_sources": self.user_sources,
            "style_prompt": self.style_prompt,
            "architecture": [cat.value for cat in self.architecture],
            "style_platform": self.style_platform,
            "output_language": self.output_language,
            "target_duration": self.target_duration,
            "target_audience": self.target_audience,
            "brand_voice": self.brand_voice,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "take_type": str(self.take_type)
        }
