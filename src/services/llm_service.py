import json
import re
from typing import List, Dict
from urllib.parse import urlparse

from groq import Groq
from config import get_settings

settings = get_settings()


class LLMSelectionError(Exception):
    pass


class LLMSelector:

    MAX_RETURN = 3

    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model

    # ==================================================
    # PUBLIC API
    # ==================================================

    def select_relevant_urls(
        self,
        company_name: str,
        urls: List[Dict[str, str]],
        objective_prompt: str = "",
    ) -> List[Dict[str, str]]:

        prompt = self._build_prompt(company_name, urls)

        try:

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a strict business intelligence analyst. "
                            "Return ONLY valid JSON."
                        )
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
            )

            content = response.choices[0].message.content.strip()

            selected = self._safe_json_parse(content)

            print("PARSED LLM OUTPUT:")
            print(selected)

            validated = self._post_validate(selected, urls)

            print("VALIDATED URLS:")
            print(validated)

            if validated:

                ranked = self._rank_results(validated)

                return ranked[: self.MAX_RETURN]

            return self._smart_fallback(urls)

        except Exception as e:

            print(f"⚠️ LLM failure: {e}")

            return self._smart_fallback(urls)

    # ==================================================
    # PROMPT
    # ==================================================

    def _build_prompt(
        self,
        company_name: str,
        urls: List[Dict[str, str]],
    ) -> str:

        candidates_text = ""

        for u in urls:

            url = u.get("url") or u.get("link", "")
            title = u.get("title", "")
            snippet = u.get("snippet", "")

            candidates_text += f"""
URL: {url}
Title: {title}
Snippet: {snippet}

"""

        return f"""
You are a professional company intelligence analyst.

Company: {company_name}

Task:
Select URLs that are truly relevant to this company.

Rules:

- Prefer official company domains
- Include subsidiaries
- Include important news
- Avoid unrelated companies
- Skip low quality directories
- Skip social media
- Use title + snippet for relevance

Candidates:

{candidates_text}

Return ONLY JSON:

{{
 "selected_urls": [
  {{
   "url": "https://example.com",
   "type": "official|subsidiary|news|partner|third-party",
   "reason": "short reason"
  }}
 ]
}}
"""

    # ==================================================
    # JSON PARSER
    # ==================================================

    def _safe_json_parse(self, content: str) -> List[Dict]:

        try:

            content = re.sub(r"```json", "", content)
            content = re.sub(r"```", "", content)

            data = json.loads(content)

            return data.get("selected_urls", [])

        except Exception:

            return []

    # ==================================================
    # POST VALIDATION
    # ==================================================

    def _post_validate(
        self,
        selected: List[Dict],
        original: List[Dict],
    ) -> List[Dict]:

        clean = []

        seen_urls = set()
        seen_domains = set()

        valid_urls = {u.get("url") or u.get("link") for u in original}

        weak_domains = [
            "zoominfo",
            "pitchbook",
            "crunchbase",
            "highperformr",
            "rocketreach",
        ]

        for item in selected:

            url = item.get("url")
            t = item.get("type")
            reason = item.get("reason", "")

            if not url or not t:
                continue

            if url not in valid_urls:
                continue

            domain = urlparse(url).netloc.replace("www.", "")

            # منع تكرار الرابط
            if url in seen_urls:
                continue

            # منع تكرار الدومين
            if domain in seen_domains:
                continue

            # فلترة مواقع ضعيفة
            if any(w in domain for w in weak_domains):
                continue

            # فلترة غير مناسبة للـ crawl
            if self._is_bad_for_crawling(url):
                continue

            seen_urls.add(url)
            seen_domains.add(domain)

            clean.append({
                "url": url,
                "type": t,
                "reason": reason
            })

        return clean

    # ==================================================
    # RANKING
    # ==================================================

    def _rank_results(self, urls: List[Dict]) -> List[Dict]:

        score_map = {

            "official": 5,
            "subsidiary": 4,
            "news": 3,
            "partner": 2,
            "third-party": 1
        }

        return sorted(
            urls,
            key=lambda x: score_map.get(x["type"], 0),
            reverse=True
        )

    # ==================================================
    # SMART FALLBACK
    # ==================================================

    def _smart_fallback(self, urls: List[Dict]) -> List[Dict]:

        print("⚡ Using smart fallback")

        clean = []
        seen_domains = set()

        for u in urls:

            url = u.get("url") or u.get("link")

            if not url:
                continue

            domain = urlparse(url).netloc.replace("www.", "")

            if domain in seen_domains:
                continue

            if self._is_bad_for_crawling(url):
                continue

            seen_domains.add(domain)

            clean.append({
                "url": url,
                "type": "official",
                "reason": "fallback"
            })

        return clean[: self.MAX_RETURN]

    # ==================================================
    # FIRECRAWL SAFETY
    # ==================================================

    def _is_bad_for_crawling(self, url: str) -> bool:

        domain = urlparse(url).netloc.lower()

        bad_domains = [
            "facebook.com",
            "instagram.com",
            "twitter.com",
            "linkedin.com",
            "youtube.com"
        ]

        if any(b in domain for b in bad_domains):
            return True

        if url.lower().endswith(".pdf"):
            return True

        return False