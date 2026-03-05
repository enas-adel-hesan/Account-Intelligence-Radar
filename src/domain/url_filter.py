from typing import List, Set, Optional, Dict
from urllib.parse import urlparse, urlunparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests
import threading
import difflib


class URLFilter:

    # ---------------------------------------------------
    # Blacklist domains
    # ---------------------------------------------------
    BLACKLIST_DOMAINS: Set[str] = {
        "wikipedia.org",
        "reddit.com",
        "quora.com",
        "medium.com",
        "scribd.com",
        "pinterest.com",
        "developer.",     # NEW
        "docs.",          # NEW
        "support."        # NEW
    }

    # ---------------------------------------------------
    # Social media
    # ---------------------------------------------------
    SOCIAL_DOMAINS: Set[str] = {
        "facebook.com",
        "instagram.com",
        "twitter.com",
        "linkedin.com",
        "youtube.com",
        "tiktok.com"
    }

    # ---------------------------------------------------
    # Documents
    # ---------------------------------------------------
    DOCUMENT_EXTENSIONS: Set[str] = {
        ".pdf", ".ppt", ".pptx", ".doc", ".docx"
    }

    # ---------------------------------------------------
    # High trust sources
    # ---------------------------------------------------
    HIGH_TRUST_DOMAINS = {
        "prnewswire.com",
        "zawya.com",
        "arabnews.com",
        "constructionweekonline.com",
        "datacenterdynamics.com",
        "techcapital.com",
        "bloomberg.com"
    }

    DIRECTORY_DOMAINS = {
        "zoominfo.com",
        "rocketreach.co",
        "leadiq.com",
        "cbinsights.com",
        "pitchbook.com",
        "craft.co"
    }

    IMPORTANT_PATH_HINTS = {
        "about",
        "company",
        "who-we-are",
        "group",
        "business",
        "division",
        "leadership",
        "management",
        "corporate",
        "profile"
    }

    BRAND_SIGNALS = {
        "about us",
        "who we are",
        "our company",
        "headquarters",
        "founded",
        "established"
    }

    _page_cache: Dict[str, bool] = {}

    _session = requests.Session()

    _executor = ThreadPoolExecutor(max_workers=20)

    _lock = threading.Lock()

    # ---------------------------------------------------
    # MAIN FILTER
    # ---------------------------------------------------
    @classmethod
    def filter(
        cls,
        urls: List[dict],
        company: str,
        max_total: int = 10,
        max_per_domain: int = 3,
        min_score: int = 30
    ) -> List[dict]:

        company = company.lower().strip()

        ranked = []
        seen = set()
        urls_clean = []

        # -------------------------------------
        # Detect official domain (improved)
        # -------------------------------------
        official_domain = cls._detect_official_domain(urls, company)

        for item in urls:

            raw = item.get("link") or item.get("url")

            if not raw:
                continue

            url = cls._normalize_url(raw)

            if not url or url in seen:
                continue

            domain = urlparse(url).netloc.lower().replace("www.", "")

            if cls._is_blacklisted(domain):
                continue

            if cls._is_social(domain):
                continue

            if cls._has_document(url):
                continue

            seen.add(url)

            urls_clean.append((url, domain, item))

        # -------------------------------------
        # VALIDATE PAGES PARALLEL
        # -------------------------------------

        futures = [
            cls._executor.submit(cls._validate_page, url, company)
            for url, _, _ in urls_clean
        ]

        validations = {}

        for (url, _, _), future in zip(urls_clean, futures):
            validations[url] = future.result()

        # -------------------------------------
        # SCORING
        # -------------------------------------

        for url, domain, item in urls_clean:

            score = cls._score(
                url,
                domain,
                company,
                official_domain,
                validations
            )

            if score < min_score:
                continue

            ranked.append({
                "url": url,
                "domain": domain,
                "score": score,
                "title": item.get("title"),
                "snippet": item.get("snippet")
            })

        ranked.sort(key=lambda x: x["score"], reverse=True)

        final = []
        counter = defaultdict(int)

        for r in ranked:

            if counter[r["domain"]] >= max_per_domain:
                continue

            final.append({
                "url": r["url"],
                "type": cls._detect_type(r["domain"]),
                "title": r["title"],
                "snippet": r["snippet"]
            })

            counter[r["domain"]] += 1

            if len(final) >= max_total:
                break

        return final

    # ---------------------------------------------------
    # Detect official domain (SMARTER)
    # ---------------------------------------------------
    @staticmethod
    def _detect_official_domain(urls, company):

        candidates = []

        for item in urls:

            raw = item.get("link") or item.get("url")

            if not raw:
                continue

            domain = urlparse(raw).netloc.lower().replace("www.", "")

            similarity = difflib.SequenceMatcher(
                None,
                company,
                domain
            ).ratio()

            if similarity > 0.6:
                candidates.append(domain)

        if candidates:
            return candidates[0]

        return None

    # ---------------------------------------------------
    # Normalize URL
    # ---------------------------------------------------
    @staticmethod
    def _normalize_url(url: str) -> Optional[str]:

        if not url.startswith(("http://", "https://")):
            return None

        p = urlparse(url.strip())

        p = p._replace(fragment="", query="")

        return urlunparse(p).rstrip("/")

    # ---------------------------------------------------
    # Filters
    # ---------------------------------------------------
    @classmethod
    def _is_blacklisted(cls, domain: str) -> bool:

        return any(b in domain for b in cls.BLACKLIST_DOMAINS)

    @classmethod
    def _is_social(cls, domain: str) -> bool:

        return any(s in domain for s in cls.SOCIAL_DOMAINS)

    @classmethod
    def _has_document(cls, url: str) -> bool:

        u = url.lower()

        return any(u.endswith(ext) for ext in cls.DOCUMENT_EXTENSIONS)

    # ---------------------------------------------------
    # Detect source type
    # ---------------------------------------------------
    @classmethod
    def _detect_type(cls, domain: str) -> str:

        if domain in cls.HIGH_TRUST_DOMAINS:
            return "news"

        if domain in cls.DIRECTORY_DOMAINS:
            return "directory"

        return "official"

    # ---------------------------------------------------
    # SCORING ENGINE (Improved)
    # ---------------------------------------------------
    @classmethod
    def _score(cls, url, domain, company, official_domain, valid_dict):

        score = 0

        # official domain boost
        if official_domain and domain == official_domain:
            score += 150

        # domain similarity
        similarity = difflib.SequenceMatcher(
            None,
            company,
            domain
        ).ratio()

        score += int(similarity * 60)

        # company mention
        if company in url:
            score += 25

        # homepage boost
        path = urlparse(url).path

        if path in ["", "/"]:
            score += 40

        # important page boost
        if any(h in url for h in cls.IMPORTANT_PATH_HINTS):
            score += 25

        # trusted news
        if domain in cls.HIGH_TRUST_DOMAINS:
            score += 30

        # directories penalty
        if domain in cls.DIRECTORY_DOMAINS:
            score -= 10

        # content validation
        if valid_dict.get(url):
            score += 40

        return score

    # ---------------------------------------------------
    # Validate page
    # ---------------------------------------------------
    @classmethod
    def _validate_page(cls, url, company):

        if url in cls._page_cache:
            return cls._page_cache[url]

        try:

            r = cls._session.get(
                url,
                timeout=4,
                stream=True,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            if r.status_code != 200:
                return False

            content = []

            for chunk in r.iter_content(4096):

                content.append(chunk)

                if len(b''.join(content)) > 60000:
                    break

            text = b''.join(content).decode(
                errors="ignore"
            ).lower()

            valid = (
                company in text
                or any(s in text for s in cls.BRAND_SIGNALS)
            )

            with cls._lock:
                cls._page_cache[url] = valid

            return valid

        except:
            return False