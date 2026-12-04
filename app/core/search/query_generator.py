# Safe Internal dependency imports
from core.dtype import TakeType, ScriptGenInput, MaterialCategory
from core.search.search_dtype import SearchQueryType, QueryPriority, ContentPurpose, SearchQuery
from utils.logger import Logger

# External Dependencies (safe to import)
import re
from itertools import combinations
from datetime import datetime, timedelta
from typing import List

"""
Module Dependencies: [search_dtype, dtype]

This module responsability is to given a `ScriptInput` object:
- Generate diverse search queries
- Ensure queries are sufficiently diverse to avoid similar results

It is not responsible for:
- Executing the search queries
- Fetching results from search engines
- Processing or analyzing search results

"""

# class TakeType(str, Enum):
#     """Different types of perspectives/takes that can be generated"""
#     EXPERT_AUTHORITY = "expert_authority"   # Speaking from expertise/credentials
#     CONTRARIAN = "contrarian"               # Going against popular opinion
#     PERSONAL_STORY = "personal_story"       # Using personal experience
#     DATA_DRIVEN = "data_driven"             # Letting numbers tell the story
#     EMOTIONAL_APPEAL = "emotional_appeal"   # Connecting on emotional level
#     PRACTICAL_FOCUS = "practical_focus"     # Focusing on actionable insights
#     INVESTIGATIVE = "investigative"         # Uncovering hidden truths
#     PHILOSOPHICAL = "philosophical"         # Deeper meaning and implications

class QueryDiversityManager:
    """Manages query diversity to avoid similar results"""

    def __init__(self, similarity_threshold: float = 0.7, job_id: int = 0):
        self.similarity_threshold = similarity_threshold
        self.generated_queries: List[str] = []
        self.job_id = job_id

    def _calculate_similarity(self, query1: str, query2: str) -> float:
        """Calculate similarity between two queries using Jaccard similarity"""
        # Normalize queries
        q1_words = set(re.findall(r'\w+', query1.lower()))
        q2_words = set(re.findall(r'\w+', query2.lower()))

        if not q1_words or not q2_words:
            return 0.0

        intersection = len(q1_words.intersection(q2_words))
        union = len(q1_words.union(q2_words))

        return intersection / union if union > 0 else 0.0

    def is_query_diverse(self, new_query: str) -> bool:
        """Check if a new query is sufficiently different from existing ones"""
        for existing_query in self.generated_queries:
            if self._calculate_similarity(new_query, existing_query) > self.similarity_threshold:
                return False
        return True

    def add_query(self, query: str) -> bool:
        """Add a query if it's diverse enough"""
        if self.is_query_diverse(query):
            Logger.debug(f"QueryGenerator: Adding : {query}", job_id=self.job_id)
            self.generated_queries.append(query)
            return True
        Logger.debug(f"QueryGenerator: Rejecting : {query}", job_id=self.job_id)
        return False

class SearchQueryGenerator:
    """Generates diverse search queries for multimedia content research"""

    # Domain patterns for intelligent domain targeting
    DOMAIN_PATTERNS = {
        MaterialCategory.ACADEMIC_RESEARCH: ["edu", "ac.uk", "ac.au"],
        MaterialCategory.GOVERNMENT_OFFICIAL: ["gov", "mil", "europa.eu"],
        MaterialCategory.ESTABLISHED_NEWS: ["reuters.com", "ap.org", "bbc.com", "npr.org"],
        MaterialCategory.SOCIAL_MEDIA: ["twitter.com", "x.com", "reddit.com", "youtube.com"],
        MaterialCategory.EXPERT_CONTENT: ["researchgate.net", "scholar.google.com"]
    }

    def __init__(self, content_purpose: ContentPurpose = ContentPurpose.EDUCATIONAL, job_id: int = 0):
        self.diversity_manager = QueryDiversityManager(job_id=job_id)
        self.content_purpose = content_purpose
        self.current_date = datetime.now()
        self.job_id = job_id

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text"""
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
        }
        words = re.findall(r'\w+', text.lower())
        return [word for word in words if word not in stop_words and len(word) > 2]

    def _get_trending_modifiers(self) -> List[str]:
        """Get trending modifiers based on current date"""
        current_year = str(self.current_date.year)
        current_month = self.current_date.strftime("%B %Y")

        modifiers = [
            f"{current_year}",
            "latest",
            "recent",
            "trending",
            f"{current_month}",
            "breaking",
            "new"
        ]

        # Add seasonal modifiers for entertainment content
        if self.content_purpose.allows_trending_focus():
            season = self._get_current_season()
            modifiers.extend([season, f"{season} {current_year}"])

        return modifiers

    def _get_current_season(self) -> str:
        """Get current season for contextual queries"""
        month = self.current_date.month
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "fall"

    def _create_search_query(
        self,
        query_text: str,
        query_type: SearchQueryType,
        target_category: MaterialCategory,
        priority: QueryPriority,
        **kwargs
    ) -> SearchQuery:
        """Create a fully configured SearchQuery object"""

        # Get domains for target category
        suggested_domains = self.DOMAIN_PATTERNS.get(target_category, [])

        # Configure based on content purpose
        if self.content_purpose.requires_high_trust():
            min_trust = "HIGH"
            if target_category in [MaterialCategory.SOCIAL_MEDIA, MaterialCategory.OPINION_EDITORIAL]:
                target_category = MaterialCategory.EXPERT_CONTENT  # Upgrade for educational content
        else:
            min_trust = priority.get_trust_requirement()

        # Set temporal parameters for trending content
        date_range = None
        if self.content_purpose.allows_trending_focus() and any(modifier in query_text.lower() for modifier in ["recent", "latest", "trending", str(self.current_date.year)]):
            # Last 6 months for trending content
            start_date = self.current_date - timedelta(days=180)
            date_range = {
                "from": start_date.strftime("%Y-%m-%d"),
                "to": self.current_date.strftime("%Y-%m-%d")
            }

        return SearchQuery(
            query_text=query_text,
            query_type=query_type,
            target_category=target_category,
            priority=priority,
            n_expected_results=priority.get_result_allocation(),
            min_trust_level=min_trust,
            include_domains=suggested_domains[:2] if suggested_domains else [],
            date_range=date_range,
            content_purpose=self.content_purpose,
            **kwargs
        )

    def _generate_core_queries(self, script_input: ScriptGenInput) -> List[SearchQuery]:
        """Generate critical core queries for the main topic"""
        queries = []

        if script_input.subject:
            # Primary subject query - CRITICAL priority
            primary_categories = self.content_purpose.get_primary_categories()

            query = self._create_search_query(
                query_text=script_input.subject,
                query_type=SearchQueryType.GENERAL,
                target_category=primary_categories[0],
                priority=QueryPriority.CRITICAL
            )

            if self.diversity_manager.add_query(query.query_text):
                queries.append(query)

            # Add trending variant for entertainment content
            if self.content_purpose.allows_trending_focus():
                trending_modifiers = self._get_trending_modifiers()
                for modifier in trending_modifiers[:2]:  # Limit to avoid explosion
                    trending_query = f"{script_input.subject} {modifier}"
                    if self.diversity_manager.add_query(trending_query):
                        queries.append(self._create_search_query(
                            query_text=trending_query,
                            query_type=SearchQueryType.TEMPORAL,
                            target_category=MaterialCategory.ESTABLISHED_NEWS,
                            priority=QueryPriority.HIGH
                        ))

        return queries

    def _generate_perspective_queries(self, script_input: ScriptGenInput) -> List[SearchQuery]:
        """Generate queries based on take type and perspective"""
        queries = []

        if not script_input.take_type or not script_input.subject:
            return queries

        base_subject = script_input.subject
        take_type = script_input.take_type

        perspective_templates = {
            TakeType.CRITICAL: [
                ("{} criticism", MaterialCategory.OPINION_EDITORIAL, QueryPriority.HIGH),
                ("{} problems", MaterialCategory.EXPERT_CONTENT, QueryPriority.HIGH),
                ("{} controversy", MaterialCategory.ESTABLISHED_NEWS, QueryPriority.MEDIUM),
                ("critics of {}", MaterialCategory.OPINION_EDITORIAL, QueryPriority.MEDIUM)
            ],
            TakeType.SUPPORTIVE: [
                ("{} benefits", MaterialCategory.EXPERT_CONTENT, QueryPriority.HIGH),
                ("{} success stories", MaterialCategory.ESTABLISHED_NEWS, QueryPriority.HIGH),
                ("{} advantages", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.MEDIUM),
                ("support for {}", MaterialCategory.GOVERNMENT_OFFICIAL, QueryPriority.MEDIUM)
            ],
            TakeType.BALANCED: [
                ("{} pros and cons", MaterialCategory.EXPERT_CONTENT, QueryPriority.HIGH),
                ("{} different perspectives", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.HIGH),
                ("{} debate", MaterialCategory.ESTABLISHED_NEWS, QueryPriority.MEDIUM),
                ("{} analysis both sides", MaterialCategory.EXPERT_CONTENT, QueryPriority.MEDIUM)
            ]
        }

        templates = perspective_templates.get(take_type, [])

        for template, category, priority in templates:
            query_text = template.format(base_subject)
            if self.diversity_manager.add_query(query_text):
                queries.append(self._create_search_query(
                    query_text=query_text,
                    query_type=SearchQueryType.FOCUSED,
                    target_category=category,
                    priority=priority
                ))

        return queries

    def _generate_evidence_queries(self, script_input: ScriptGenInput) -> List[SearchQuery]:
        """Generate queries for finding specific evidence and data"""
        queries = []

        if not script_input.subject:
            return queries

        evidence_templates = [
            ("{} research study", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.HIGH),
            ("{} statistics", MaterialCategory.GOVERNMENT_OFFICIAL, QueryPriority.HIGH),
            ("{} data analysis", MaterialCategory.EXPERT_CONTENT, QueryPriority.MEDIUM),
            ("{} scientific evidence", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.MEDIUM)
        ]

        # Add current year for recent data
        current_year = str(self.current_date.year)
        evidence_templates.extend([
            (f"{{}} study {current_year}", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.HIGH),
            (f"{{}} statistics {current_year}", MaterialCategory.GOVERNMENT_OFFICIAL, QueryPriority.MEDIUM)
        ])

        for template, category, priority in evidence_templates:
            query_text = template.format(script_input.subject)
            if self.diversity_manager.add_query(query_text):
                queries.append(self._create_search_query(
                    query_text=query_text,
                    query_type=SearchQueryType.EVIDENCE,
                    target_category=category,
                    priority=priority,
                    file_types=["pdf"] if category == MaterialCategory.ACADEMIC_RESEARCH else []
                ))

        return queries

    def _generate_contextual_queries(self, script_input: ScriptGenInput) -> List[SearchQuery]:
        """Generate queries for background and contextual information"""
        queries = []

        if not script_input.subject:
            return queries

        contextual_templates = [
            ("{} background", MaterialCategory.REFERENCE_SOURCES, QueryPriority.LOW),
            ("{} history", MaterialCategory.REFERENCE_SOURCES, QueryPriority.LOW),
            ("{} overview", MaterialCategory.EXPERT_CONTENT, QueryPriority.MEDIUM),
            ("what is {}", MaterialCategory.REFERENCE_SOURCES, QueryPriority.LOW)
        ]

        # Add theme-based contextual queries
        if script_input.general_theme and script_input.general_theme != script_input.subject:
            contextual_templates.extend([
                (f"{{}} in context of {script_input.general_theme}", MaterialCategory.EXPERT_CONTENT, QueryPriority.MEDIUM),
                (f"{script_input.general_theme} {{}} relationship", MaterialCategory.ACADEMIC_RESEARCH, QueryPriority.MEDIUM)
            ])

        for template, category, priority in contextual_templates:
            query_text = template.format(script_input.subject)
            if self.diversity_manager.add_query(query_text):
                queries.append(self._create_search_query(
                    query_text=query_text,
                    query_type=SearchQueryType.GENERAL,
                    target_category=category,
                    priority=priority
                ))

        return queries

    def _generate_keyword_combination_queries(self, script_input: ScriptGenInput) -> List[SearchQuery]:
        """Generate queries from keyword combinations"""
        queries = []

        if not script_input.keywords:
            return queries

        keywords = script_input.keywords if isinstance(script_input.keywords, list) else [script_input.keywords]

        # Single keyword queries
        for keyword in keywords[:5]:  # Limit to prevent explosion
            if self.diversity_manager.add_query(keyword):
                # Determine category based on content purpose
                primary_categories = self.content_purpose.get_primary_categories()
                queries.append(self._create_search_query(
                    query_text=keyword,
                    query_type=SearchQueryType.FOCUSED,
                    target_category=primary_categories[0] if primary_categories else MaterialCategory.EXPERT_CONTENT,
                    priority=QueryPriority.MEDIUM
                ))

        # Keyword pairs for deeper connections
        for k1, k2 in combinations(keywords[:4], 2):  # Limit combinations
            combined_query = f"{k1} {k2}"
            if self.diversity_manager.add_query(combined_query):
                queries.append(self._create_search_query(
                    query_text=combined_query,
                    query_type=SearchQueryType.SPECIFIC,
                    target_category=MaterialCategory.EXPERT_CONTENT,
                    priority=QueryPriority.LOW
                ))

        return queries

    def generate_diverse_queries(self, script_input: ScriptGenInput, max_queries: int = 10) -> List[SearchQuery]:
        """Generate a diverse set of search queries optimized for multimedia content creation"""
        self.diversity_manager = QueryDiversityManager()  # Reset for each generation
        all_queries = []

        # Generate queries in priority order
        query_generators = [
            self._generate_core_queries,
            self._generate_perspective_queries,
            self._generate_evidence_queries,
            self._generate_contextual_queries,
            self._generate_keyword_combination_queries
        ]

        for generator in query_generators:
            if len(all_queries) >= max_queries:
                break

            new_queries = generator(script_input)
            remaining_slots = max_queries - len(all_queries)
            all_queries.extend(new_queries[:remaining_slots])

        # Sort by priority to ensure critical queries are processed first
        priority_order = {
            QueryPriority.CRITICAL: 0,
            QueryPriority.HIGH: 1,
            QueryPriority.MEDIUM: 2,
            QueryPriority.LOW: 3
        }

        # Sort queries by priority (critical first)
        all_queries.sort(key=lambda q: priority_order.get(q.priority, 4))
        Logger.debug(f"Generated {len(all_queries)} queries for script input: {script_input.subject}", job_id=self.job_id)

        return all_queries

    def set_content_purpose(self, purpose: ContentPurpose):
        """Update the content purpose for different query strategies"""
        self.content_purpose = purpose

if __name__ == "__main__":

    from core.dtype import BlockCategory
    # Example usage
    script_input = ScriptGenInput(
        general_theme="Climate Change",
        subject="Impact of Climate Change on Coastal Cities",
        keywords=["climate change", "coastal cities", "sea level rise"],
        user_sources=["https://example.com/study1", "https://example.com/study2"],
        style_prompt="Informative and engaging",
        architecture=[BlockCategory.HOOK, BlockCategory.INTRO, BlockCategory.FACTS, BlockCategory.TAKE, BlockCategory.CONCLUSION]
    )

    generator = SearchQueryGenerator(content_purpose=ContentPurpose.EDUCATIONAL)
    queries = generator.generate_diverse_queries(script_input)

    for query in queries:
        print(query.query_text, query.target_category, query.priority)