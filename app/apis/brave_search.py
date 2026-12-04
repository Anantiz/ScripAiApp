import os
import re
import time
import logging
import httpx
from dotenv import load_dotenv, find_dotenv
from typing import List, Dict, Any
from urllib.parse import urlparse

from utils.rate_limiter import RateLimiter

from core.search.search_dtype import SearchQuery, SearchQueryType, SearchResult
from core.dtype import MaterialCategory

# --- Brave Search Class (Singleton) ---

class BraveSearch:
    """Brave Search API wrapper with class-level initialization (non-instantiable)"""
    _initialized = False
    rate_limiter = None
    api_key = None
    base_url = "https://api.search.brave.com/res/v1/web/search"
    logger = None

    def __init__(self):
        raise RuntimeError("This class cannot be instantiated - use class methods directly")

    @classmethod
    def _initialize(cls):
        """One-time thread-safe class initialization"""
        # Initialize rate limiter
        cls.rate_limiter = RateLimiter(max_calls=1, period=2)

        # Configure logging
        log_path = "logs/brave_search.log"
        os.makedirs(os.path.dirname(log_path), exist_ok=True)

        cls.logger = logging.getLogger("brave_search")
        cls.logger.setLevel(logging.INFO)
        cls.logger.propagate = False

        if not cls.logger.handlers:
            handler = logging.FileHandler(log_path)
            handler.setFormatter(
                logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            )
            cls.logger.addHandler(handler)

        # Load API credentials
        load_dotenv(find_dotenv())
        cls.api_key = os.getenv("BRAVE_API_KEY")
        if not cls.api_key:
            raise EnvironmentError("BRAVE_API_KEY environment variable not found")

        cls._initialized = True

    DOMAIN_PATTERNS = {
        MaterialCategory.ACADEMIC_RESEARCH: [
            r'\.edu(?:/|$)',  # Matches .edu at end or followed by /
            r'\.ac\.',        # Matches .ac. anywhere (for international academic domains)
            r'scholar\.google',
            r'arxiv\.org',
            r'pubmed\.ncbi',
            r'jstor\.org',
            r'researchgate\.net',
            r'springer\.com',
            r'nature\.com',
            r'sciencedirect\.com',
            r'ieee\.org',
            r'acm\.org'
        ],
        MaterialCategory.GOVERNMENT_OFFICIAL: [
            r'\.gov(?:/|$)',  # Matches .gov at end or followed by /
            r'\.mil(?:/|$)',  # Matches .mil at end or followed by /
            r'europa\.eu',
            r'un\.org',
            r'who\.int',
            r'worldbank\.org',
            r'imf\.org',
            r'oecd\.org'
        ],
        MaterialCategory.ESTABLISHED_INSTITUTIONS: [
            r'reuters\.com',
            r'ap\.org',
            r'bbc\.com',
            r'npr\.org',
            r'pbs\.org',
            r'cnn\.com',
            r'nytimes\.com',
            r'wsj\.com',
            r'economist\.com',
            r'ft\.com',
            r'guardian\.com'
        ],
        MaterialCategory.ESTABLISHED_NEWS: [
            r'washingtonpost\.com',
            r'latimes\.com',
            r'usatoday\.com',
            r'abcnews\.go\.com',
            r'cbsnews\.com',
            r'nbcnews\.com',
            r'politico\.com',
            r'axios\.com',
            r'thehill\.com'
        ],
        MaterialCategory.REFERENCE_SOURCES: [
            r'wikipedia\.org',
            r'britannica\.com',
            r'merriam-webster\.com',
            r'dictionary\.com',
            r'investopedia\.com',
            r'howstuffworks\.com'
        ],
        MaterialCategory.SOCIAL_MEDIA: [
            r'twitter\.com',
            r'x\.com',
            r'facebook\.com',
            r'instagram\.com',
            r'linkedin\.com',
            r'reddit\.com',
            r'youtube\.com',
            r'tiktok\.com',
            r'medium\.com',
            r'substack\.com'
        ]
    }

    @classmethod
    def _extract_domain(cls, url: str) -> str:
        """Extract the domain from a full URL"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # Remove www. prefix if present
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return url.lower()

    @classmethod
    def _categorize_result(cls, result: Dict[str, Any]) -> MaterialCategory:
        """Categorize a search result based on URL and content analysis"""
        url = result.get('url', '').lower()
        title = result.get('title', '').lower()
        description = result.get('description', '').lower()

        # Extract domain for better matching
        domain = cls._extract_domain(url)

        # Check domain patterns - updated approach
        for category, patterns in cls.DOMAIN_PATTERNS.items():
            for pattern in patterns:
                # For .edu/.gov patterns, check both the full URL and extracted domain
                if pattern.endswith(r'(?:/|$)'):
                    # These are the TLD patterns - check against full URL and domain
                    if re.search(pattern, url) or re.search(pattern.replace(r'(?:/|$)', '$'), domain):
                        return category
                else:
                    # Regular domain patterns - check against full URL
                    if re.search(pattern, url):
                        return category

        # Content-based heuristics (unchanged)
        academic_keywords = ['research', 'study', 'analysis', 'journal', 'peer-reviewed']
        opinion_keywords = ['opinion', 'editorial', 'blog', 'personal', 'thinks']
        commercial_keywords = ['buy', 'sale', 'product', 'price', 'shop', 'store']

        content = f"{title} {description}"

        if any(keyword in content for keyword in academic_keywords):
            return MaterialCategory.EXPERT_CONTENT
        elif any(keyword in content for keyword in opinion_keywords):
            return MaterialCategory.OPINION_EDITORIAL
        elif any(keyword in content for keyword in commercial_keywords):
            return MaterialCategory.COMMERCIAL_CONTENT

        return MaterialCategory.OTHER

    @classmethod
    def _build_query_string(cls, search_query: SearchQuery) -> str:
        """Build an optimized query string based on search parameters"""
        base_query = search_query.query_text
        if not isinstance(base_query, str):
            raise ValueError("Query must be a string")
        if not base_query.strip():
            raise ValueError("Query string cannot be empty")

        # Add domain filters
        if search_query.include_domains:
            domain_filter = " OR ".join([f"site:{domain}" for domain in search_query.include_domains])
            base_query = f"({base_query}) AND ({domain_filter})"

        if search_query.exclude_domains:
            exclude_filter = " ".join([f"-site:{domain}" for domain in search_query.exclude_domains])
            base_query = f"{base_query} {exclude_filter}"

        # Add file type filters
        if search_query.file_types:
            filetype_filter = " OR ".join([f"filetype:{ft}" for ft in search_query.file_types])
            base_query = f"({base_query}) AND ({filetype_filter})"

        # Query type optimizations
        if search_query.query_type == SearchQueryType.EVIDENCE:
            base_query = f'"{base_query}" OR (evidence AND {base_query}) OR (data AND {base_query})'
        elif search_query.query_type == SearchQueryType.SPECIFIC:
            base_query = f'"{base_query}"'
        return base_query

    @classmethod
    def _apply_trust_filtering(cls, results: List[SearchResult], min_trust_level: str) -> List[SearchResult]:
        """Filter results based on minimum trust level"""
        trust_hierarchy = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
        min_level = trust_hierarchy.get(min_trust_level, 2)

        filtered_results = []
        for result in results:
            result_level = trust_hierarchy.get(result.trust_level, 1)
            if result_level >= min_level:
                filtered_results.append(result)

        return filtered_results

    @classmethod
    def _calculate_confidence_score(cls, result: Dict[str, Any], category: MaterialCategory) -> float:
        """Calculate confidence score for categorization"""
        score = 0.5  # Base score

        url = result.get('url', '').lower()

        # Domain-based confidence boost
        for cat, patterns in cls.DOMAIN_PATTERNS.items():
            if cat == category:
                for pattern in patterns:
                    if re.search(pattern, url):
                        score += 0.3
                        break

        # Age-based adjustment (newer content gets slight boost for some categories)
        page_age = result.get('page_age', '')
        if 'hours' in page_age or 'day' in page_age:
            if category in [MaterialCategory.ESTABLISHED_NEWS, MaterialCategory.SOCIAL_MEDIA]:
                score += 0.1

        return min(score, 1.0)

    @classmethod
    async def search_advanced(cls, search_query: SearchQuery) -> Dict[str, Any]:
        """
        Perform an advanced search with intelligent filtering and categorization.

        Args:
            search_query: SearchQuery object with all search parameters

        Returns:
            Dictionary containing categorized and filtered results with metadata
        """
        start_time = time.time()

        try:
            # Build optimized query
            optimized_query:str = cls._build_query_string(search_query)

            # Prepare API parameters
            headers = {
                "X-Subscription-Token": cls.api_key,
                "Accept": "application/json"
            }

            params = {
                "q": optimized_query,
                "count": min(search_query.n_expected_results * 2, 30),  # Get extra for filtering
                "safesearch": search_query.moderation_level,
                "country": search_query.search_region if search_query.search_region != "global" else "US",
            }

            cls.logger.debug(f"Params: {params}, query_len= {len(optimized_query)}")
            # Make API call
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with cls.rate_limiter:
                    response = await client.get(cls.base_url, headers=headers, params=params)
                response.raise_for_status()
                raw_results: dict = response.json()

            # Process and categorize results
            processed_results: list[SearchResult] = []
            web_results = raw_results.get('web', {}).get('results', [])

            for raw_result in web_results:
                category = cls._categorize_result(raw_result)
                confidence = cls._calculate_confidence_score(raw_result, category)

                search_result = SearchResult(
                    title=raw_result.get('title', ''),
                    url=raw_result.get('url', ''),
                    description=raw_result.get('description', ''),
                    category=category,
                    trust_level=category.get_trust_level(),
                    bias_risk=category.is_bias_prone(),
                    page_age=raw_result.get('page_age'),
                    language=raw_result.get('language'),
                    family_friendly=raw_result.get('family_friendly', True),
                    confidence_score=confidence
                )
                processed_results.append(search_result)

            # Apply trust filtering
            filtered_results: List[SearchResult] = cls._apply_trust_filtering(processed_results, search_query.min_trust_level)

            # Sort by confidence score and trust level
            filtered_results.sort(key=lambda x: (
                {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}.get(x.trust_level, 1),
                x.confidence_score
            ), reverse=True)

            # Limit to requested number of results
            final_results: List[SearchResult] = filtered_results[:search_query.n_expected_results]
            end_time = time.time()

            # Create response metadata
            metadata = {
                "query_info": {
                    "original_query": search_query.query_text,
                    "optimized_query": optimized_query,
                    "query_type": search_query.query_type.value,
                    "search_region": search_query.search_region,
                    "moderation_level": search_query.moderation_level
                },
                "result_stats": {
                    "total_found": len(web_results),
                    "after_filtering": len(filtered_results),
                    "returned": len(final_results),
                    "processing_time": f"{end_time - start_time:.3f}s"
                },
                "trust_distribution": {
                    level: len([r for r in final_results if r.trust_level == level])
                    for level in ["HIGH", "MEDIUM", "LOW"]
                },
                "category_distribution": {
                    category.name: len([r for r in final_results if r.category == category])
                    for category in MaterialCategory
                    if len([r for r in final_results if r.category == category]) > 0
                }
            }

            # Log the search
            cls.logger.info(f"Advanced Search - Query: {search_query.query_text}, "
                            f"Type: {search_query.query_type.value}, "
                            f"Results: {len(final_results)}/{len(web_results)}, "
                            f"Time: {end_time - start_time:.3f}s")

            return {
                "results": final_results,
                "metadata": metadata,
                "raw_response": raw_results  # Include for debugging/additional processing
            }

        except Exception as e:
            cls.logger.error(f"Error in advanced search: {e}")
            raise


BraveSearch._initialize() # Ensure singleton is initialized on import


###################################
# --- Advanced Search Helpers --- #

class SearchBuilder:
    """Builder pattern for constructing complex search queries"""

    def __init__(self, query_text: str):
        self.query = SearchQuery(query_text=query_text)

    def for_evidence(self) -> 'SearchBuilder':
        self.query.query_type = SearchQueryType.EVIDENCE
        return self

    def for_research(self) -> 'SearchBuilder':
        self.query.query_type = SearchQueryType.SPECIFIC
        self.query.target_category = MaterialCategory.ACADEMIC_RESEARCH
        self.query.min_trust_level = "HIGH"
        return self

    def high_trust_only(self) -> 'SearchBuilder':
        self.query.min_trust_level = "HIGH"
        return self

    def exclude_bias_prone(self) -> 'SearchBuilder':
        # This would be handled in the filtering logic
        return self

    def from_domains(self, domains: List[str]) -> 'SearchBuilder':
        self.query.include_domains = domains
        return self

    def exclude_domains(self, domains: List[str]) -> 'SearchBuilder':
        self.query.exclude_domains = domains
        return self

    def recent_only(self, days: int = 30) -> 'SearchBuilder':
        from datetime import datetime, timedelta
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        self.query.date_range = {
            "from": start_date.isoformat("%Y-%m-%d"),
            "to": end_date.isoformat("%Y-%m-%d")
        }
        return self

    def file_types(self, types: List[str]) -> 'SearchBuilder':
        self.query.file_types = types
        return self

    def build(self) -> SearchQuery:
        return self.query

async def search_for_research(query: str, count: int = 10) -> Dict[str, Any]:
    """Search specifically for high-trust research content"""
    search_query = SearchBuilder(query).for_research().build()
    return await BraveSearch().search_advanced(search_query)

async def search_for_evidence(query: str, count: int = 10) -> Dict[str, Any]:
    """Search specifically for evidence and data"""
    search_query = SearchBuilder(query).for_evidence().high_trust_only().build()
    return await BraveSearch().search_advanced(search_query)
