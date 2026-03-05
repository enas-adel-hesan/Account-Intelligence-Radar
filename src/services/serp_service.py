import requests
from typing import List, Dict
from config import get_settings
from utils.logger import get_logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from requests.exceptions import HTTPError, RequestException, Timeout

settings = get_settings()
logger = get_logger("SerpService")


class SerpService:
    """Service to interact with SerpAPI and fetch search results."""

    SEARCH_URL = "https://serpapi.com/search"

    def __init__(self, api_key: str = settings.serpapi_api_key):
        self.api_key = api_key

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(RequestException)
    )
    def search(self, query: str, num_results: int = 10) -> List[Dict]:

        logger.info(f"🚀 Sending query to SerpAPI: {query}")
        params = {
            "q": query,
            "engine": "google",
            "num": num_results,
            "api_key": self.api_key
        }

        try:
            response = requests.get(self.SEARCH_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            results = data.get("organic_results", [])
            logger.info(f"✅ {len(results)} results fetched for query")
            return results
        except HTTPError as e:
            logger.warning(f"⚠️ SerpAPI returned HTTP error: {e}")
            raise
        except Timeout:
            logger.warning("⚠️ Request timed out")
            raise
        except ValueError:
            logger.error("❌ Failed to parse JSON from SerpAPI response")
            return []