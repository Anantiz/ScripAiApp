# Safe Internal dependency imports
from core.dtype import MaterialCategory

# External Dependencies (safe to import)
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Dict

"""
Module Dependencies: [dtypes]

This module is responsible for:
- Defining dataclasses and types for search queries and results

It is not responsible for:
- Generating or executing search queries
- Fetching or processing search results
- Performing any network operations

"""

class SearchQueryType(str, Enum):
    """Different types of search queries for diverse research needs"""
    GENERAL = "general"     # Broad topic exploration
    FOCUSED = "focused"     # Specific aspect of a topic
    SPECIFIC = "specific"   # Very targeted query
    EVIDENCE = "evidence"   # Looking for specific evidence or data
    TEMPORAL = "temporal"   # Time-sensitive queries


class QueryPriority(Enum):
    """Priority levels for search queries"""
    CRITICAL = "critical"   # Must-have results for core content
    HIGH = "high"           # Important supporting content
    MEDIUM = "medium"       # Nice-to-have additional context
    LOW = "low"             # Background/optional content

    def get_result_allocation(self) -> int:
        """Get number of results to allocate based on priority"""
        allocation_map = {
            self.CRITICAL: 8,
            self.HIGH: 6,
            self.MEDIUM: 4,
            self.LOW: 2
        }
        return allocation_map[self]

    def get_trust_requirement(self) -> str:
        """Get minimum trust level based on priority"""
        trust_map = {
            self.CRITICAL: "CRITICAL",
            self.HIGH: "HIGH",
            self.MEDIUM: "MEDIUM",
            self.LOW: "LOW"
        }
        return trust_map[self]

class ContentPurpose(Enum):
    """Purpose of the content being generated"""
    EDUCATIONAL = "educational"        # Factual, high-trust content
    SCIENTIFIC = "scientific"          # Academic, peer-reviewed content
    ENTERTAINMENT = "entertainment"    # Trending, engaging content
    NEWS_ANALYSIS = "news_analysis"    # Current events, timely content
    OPINION_PIECE = "opinion_piece"    # Balanced perspectives, debate content

    def get_primary_categories(self) -> List[MaterialCategory]:
        """Get preferred material categories for this content purpose"""
        category_map = {
            self.EDUCATIONAL: [
                MaterialCategory.ACADEMIC_RESEARCH,
                MaterialCategory.GOVERNMENT_OFFICIAL,
                MaterialCategory.REFERENCE_SOURCES
            ],
            self.SCIENTIFIC: [
                MaterialCategory.ACADEMIC_RESEARCH,
                MaterialCategory.EXPERT_CONTENT,
                MaterialCategory.GOVERNMENT_OFFICIAL
            ],
            self.ENTERTAINMENT: [
                MaterialCategory.SOCIAL_MEDIA,
                MaterialCategory.ESTABLISHED_NEWS,
                MaterialCategory.EXPERT_CONTENT
            ],
            self.NEWS_ANALYSIS: [
                MaterialCategory.ESTABLISHED_NEWS,
                MaterialCategory.ESTABLISHED_INSTITUTIONS,
                MaterialCategory.EXPERT_CONTENT
            ],
            self.OPINION_PIECE: [
                MaterialCategory.OPINION_EDITORIAL,
                MaterialCategory.EXPERT_CONTENT,
                MaterialCategory.ESTABLISHED_NEWS
            ]
        }
        return category_map[self]

    def allows_trending_focus(self) -> bool:
        """Whether this purpose benefits from trending/recent content"""
        return self in {self.ENTERTAINMENT, self.NEWS_ANALYSIS}

    def requires_high_trust(self) -> bool:
        """Whether this purpose requires high-trust sources"""
        return self in {self.EDUCATIONAL, self.SCIENTIFIC}

@dataclass
class SearchQuery:
    """Enhanced SearchQuery with priority and multimedia content support"""
    query_text: str
    query_type: SearchQueryType = SearchQueryType.GENERAL
    search_language: str = "en"
    search_region: str = "global"
    search_engine: str = "default"
    target_category: Optional[MaterialCategory] = None
    priority: Optional['QueryPriority'] = None
    n_expected_results: int = 10
    min_trust_level: str = "MEDIUM"
    moderation_level: str = "moderate"  # Options: strict, moderate, off

    # Advanced filtering options
    exclude_domains: List[str] = field(default_factory=list)
    include_domains: List[str] = field(default_factory=list)
    date_range: Optional[Dict[str, str]] = None  # {"from": "2023-01-01", "to": "2024-01-01"}
    file_types: List[str] = field(default_factory=list)  # ["pdf", "doc", etc.]

    # Multimedia content specific
    content_purpose: Optional['ContentPurpose'] = None
    fallback_strategy: str = "broaden_search"  # Options: broaden_search, retry_similar, skip

    def __repr__(self):
        """ Make a json string representation for easy logging """
        return f"{{'query_text': '{self.query_text}', 'query_type': '{self.query_type}', 'search_language': '{self.search_language}', 'search_region': '{self.search_region}', 'search_engine': '{self.search_engine}', 'target_category': '{self.target_category}', 'priority': '{self.priority}', 'n_expected_results': {self.n_expected_results}, 'min_trust_level': '{self.min_trust_level}', 'moderation_level': '{self.moderation_level}'}}"


@dataclass
class SearchResult:
    """Enhanced search result with categorization and trust scoring"""
    title: str
    url: str
    description: str
    category: MaterialCategory
    trust_level: str
    bias_risk: bool

    page_age: Optional[str] = None
    language: Optional[str] = None
    family_friendly: bool = True
    confidence_score: float = 0.0  # Internal confidence in categorization
    fetched_content: Optional[str] = None
    ai_summary: Optional[str] = None

    def __repr__(self):
        return f"{{'url': '{self.url}', 'title': '{self.title}', 'description': '{self.description}', 'category': '{self.category}', 'trust_level': '{self.trust_level}', 'bias_risk': {self.bias_risk}, 'confidence_score': {self.confidence_score}}}"

    def trust_score(self) -> float:
        """Calculate trust score based on category and bias risk"""
        # TODO: Implement a more sophisticated trust scoring algorithm
        return 1.0