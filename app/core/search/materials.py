from core.dtype import MaterialCategory

import json
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Material:
    """ Material class with search context and AI-ready summary"""

    raw_content: str
    basic_description: str
    ai_summary: str
    category: MaterialCategory = MaterialCategory.OTHER

    url: Optional[str] = None
    title: Optional[str] = None
    trust_score: Optional[float|None] = None  # 0-1 calculated from category + content analysis
    relevance_score: Optional[float|None] = None  # 0-1 relevance to original input

    bias_indicators: List[str] = field(default_factory=list)
    key_claims: List[str] = field(default_factory=list)
    extracted_at: datetime = field(default_factory=datetime.now)

    def __str__(self):
        return json.dumps(self.to_dict(), indent=2)

    def light_str(self) -> str:
        """
        Generate a lightweight string representation.
        This is useful for quick logging.
        """
        return f"Material(title={self.title}, category={self.category.name})"

    def to_dict(self) -> dict:
        """
        Convert to a dict representation.
        This is useful for serialization or storage.
        """
        return {
            "raw_content": self.raw_content,
            "basic_description": self.basic_description,
            "ai_summary": self.ai_summary,
            "category": self.category.name,
            "url": self.url,
            "title": self.title,
            "trust_score": self.trust_score,
            "relevance_score": self.relevance_score,
            "bias_indicators": self.bias_indicators,
            "key_claims": self.key_claims,
            "extracted_at": self.extracted_at.strftime("%Y-%m-%d %H:%M:%S")
        }

    def get_llm_context(self) -> str:
        """Returns formatted string optimized for LLM consumption"""
        return f"""
        Source: {self.url} (Trust: {self.trust_score:.2f})/1
        Category: {self.category.name}
        Summary: {self.ai_summary}
        Key Claims: {'; '.join(self.key_claims)}
        """

    def is_reliable(self, threshold: float = 0.6) -> bool:
        """Quick reliability check based on trust score"""
        return self.trust_score >= threshold
