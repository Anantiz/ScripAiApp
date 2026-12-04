# Safe Internal dependency imports
from core.dtype import MaterialType
from core.search.search_dtype import SearchQuery, SearchResult
from apis.brave_search import BraveSearch
from apis.llm_jobs import chat_once, MistralAIModels
from utils.logger import Logger
from utils.html_utils import cleanup_html

# Other Internal Dependencies (be careful with these)
from core.search.materials import Material

# External Dependencies (safe to import)
import traceback
import asyncio
import httpx
import json
from dataclasses import dataclass
from typing import Optional, List, Dict

import logging
# Optionally, disable any existing console logging
logging.getLogger("httpx").propagate = False  # Prevents duplicate logs in terminal (if needed)

def load_banned_urls(path="app/data/banned_websites.json") -> set:
    """Load banned URLs from a JSON file."""
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            return set(data.get("banned_websites", []))
    except Exception as e:
        logging.error(f"Failed to load banned URLs from {path}: {e}")
        return set()
BANNED_URLS = load_banned_urls()

def is_banned_url(url: str) -> bool:
    """Check if a URL is in the banned list. Mostly for urls that are a waste of time."""
    # First extract the domain from the URL
    from urllib.parse import urlparse
    parsed_url = urlparse(url)
    domain = parsed_url.netloc
    # Check if the domain is in the banned URLs
    if domain in BANNED_URLS:
        return True
    return False

async def fetch_urls(urls: List[str]) -> List[str]:
    """Fetch multiple URLs concurrently and return their raw results."""
    async with httpx.AsyncClient() as client:
        tasks = []
        for url in urls:
            tasks.append(asyncio.create_task(client.get(url)))
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        return [resp.text if isinstance(resp, httpx.Response) and resp.status_code == 200 else "" for resp in responses]

@dataclass
class ResearchResults:
    """Container for all Stage 1 research outputs"""
    materials: List[Material]
    search_queries_used: List[SearchQuery]
    coverage_analysis: Optional[Dict[str, float]]   # How well each topic area was covered
    reliability_summary: Optional[Dict[str, int]]   # Count by trust level
    bias_detection: Optional[Dict[str, List[str]]]  # Detected biases by category
    research_gaps: Optional[List[str]]              # Areas needing more research

    def is_empty(self) -> bool:
        """Check if the research results are empty"""
        return len(self.materials) == 0

    def get_llm_context(self) -> str:
        """Get LLM context for all materials"""
        return "\n\n".join([material.get_llm_context() for material in self.materials])

    def get_high_trust_materials(self) -> List[Material]:
        """Filter for most reliable sources"""
        return [m for m in self.materials if m.is_reliable(0.8)]

    def get_materials_by_type(self, material_type: MaterialType) -> List[Material]:
        """Get materials of specific type"""
        return [m for m in self.materials if m.type == material_type]

    def extend(self, research_results: 'ResearchResults') -> None:
        """Extend current results with another ResearchResults object"""
        self.materials.extend(research_results.materials)
        self.search_queries_used.extend(research_results.search_queries_used)
        # Extend other fields as needed, or handle them separately
        # For simplicity, we assume they are not extended in this example

    AI_SUMMARY_PROMPT = (
        "You are an AI assistant tasked with summarizing web content."
        "Provide a concise summary that captures the main points and key information."
        "You do not need to include any HTML tags or formatting."
        "You should keep your answer as direct and informative, do not use any filler words or phrases."
        "Include: An overview, key points, and any important details, opinions and claims made in the content."
    )

    @staticmethod
    async def _gather_search_results(queries: List[SearchQuery], job_id: int) -> Dict[str, SearchResult]:
        """Step 1: Gather search results from multiple queries."""
        searches: Dict[str, SearchResult] = {}

        async def search_single_query(query: SearchQuery) -> None:
            try:
                results: dict = await BraveSearch.search_advanced(query)
                results: List[SearchResult] = results['results']
                # ret = MOCK_SEARCH_RESULTS # Don't spam Brave search in tests
                update = {}
                for result in results:
                    if is_banned_url(result.url):
                        Logger.debug(f"Skipping banned URL: {result.url}", job_id=job_id)
                        continue
                    if result.url in searches:
                        Logger.debug(f"Duplicate URL found, skipping: {result.url}", job_id=job_id)
                        continue
                    update[result.url] = result
                searches.update(update)
            except Exception as e:
                Logger.error(f"Error during search for query '{query}': {e}", job_id=job_id)
                traceback.print_exc()
        tasks = [asyncio.create_task(search_single_query(query)) for query in queries]
        await asyncio.gather(*tasks)
        return searches

    @staticmethod
    async def _fetch_and_populate_content(searches: Dict[str, SearchResult], job_id: int) -> int:
        """Step 2: Fetch raw content for each URL and populate search results."""
        failed_requests = 0
        fetched_content: List[str] = await fetch_urls(list(searches.keys()))
        for key in searches.keys():  # Normally the order of keys is the same here than in `fetch_urls`
            txt = fetched_content.pop(0).strip()  # Get the raw content for each URL
            if not txt:
                failed_requests += 1
                Logger.debug(f"Empty content for URL: {key}", job_id=job_id)
                searches[key].fetched_content = ""
            else:
                searches[key].fetched_content = cleanup_html(txt)  # Clean up HTML content

        if failed_requests > 0:
            Logger.warning(f"Failed to fetch content for {failed_requests}/{len(searches)} URLs. Some search results may be missing raw content.", job_id=job_id)
        Logger.debug(f"{len(searches) - failed_requests} usable materials", job_id=job_id)

        return failed_requests

    @staticmethod
    async def _generate_ai_summaries(searches: Dict[str, SearchResult], job_id: int) -> None:
        """Step 3: Generate AI summaries for each search result."""
        async def generate_single_summary(search_result: SearchResult) -> None:
            """Generate an AI summary for the given content."""
            if not search_result.fetched_content:
                search_result.ai_summary = "N/A"
            else:
                prompt = {
                    'system': ResearchResults.AI_SUMMARY_PROMPT,
                    'user': search_result.fetched_content
                }
                search_result.ai_summary = await chat_once(prompt=prompt, model=MistralAIModels.BROKE)

        tasks = [asyncio.create_task(generate_single_summary(search_result)) for search_result in searches.values()]
        await asyncio.gather(*tasks)

    @staticmethod
    def _convert_to_materials(searches: Dict[str, SearchResult]) -> List[Material]:
        """Step 4: Process search results into Material objects."""
        materials = []
        for search_result in searches.values():
            material = Material(
                raw_content=search_result.fetched_content,
                basic_description=search_result.description,
                ai_summary=search_result.ai_summary,
                category=search_result.category,
                url=search_result.url,
                title=search_result.title,
                trust_score=search_result.trust_score(),
            )
            materials.append(material)
        return materials

    @staticmethod
    def _filter_materials(materials: List[Material], max_materials: int) -> List[Material]:
        """ Ignore for now --"""
        return materials

    @staticmethod
    async def research(queries: List[SearchQuery], urls: List[str], max_materials: int = 50, job_id: int = 0) -> 'ResearchResults':
        """Main research method that orchestrates the research process."""
        # Step 1: Gather search results from all queries
        searches = await ResearchResults._gather_search_results(queries, job_id)
        # Step 1.5: Add user-provided URLs to the search results
        for url in urls:
            if url not in searches:
                category = BraveSearch._categorize_result({"url": url})
                searches[url] = SearchResult(
                    title="User Provided URL N/A",
                    url=url,
                    description="User provided URL N/A",
                    category=category,
                    trust_level=category.get_trust_level(),
                    bias_risk=False,
                    fetched_content=None,
                    ai_summary=""
                )

        # Step 2: Fetch raw content for each URL
        await ResearchResults._fetch_and_populate_content(searches, job_id)

        # Step 3: Generate AI summaries for each search result
        await ResearchResults._generate_ai_summaries(searches, job_id)

        # Step 4: Convert search results to Material objects
        materials = ResearchResults._convert_to_materials(searches)

        # Step 5: Filter materials
        materials = ResearchResults._filter_materials(materials, max_materials)

        return ResearchResults(
            materials=materials,
            search_queries_used=queries,
            coverage_analysis=None,  # Placeholder for coverage analysis
            reliability_summary=None,  # Placeholder for reliability summary
            bias_detection=None,  # Placeholder for bias detection
            research_gaps=None  # Placeholder for research gaps
        )
