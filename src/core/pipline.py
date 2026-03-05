
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List

from services.serp_service import SerpService
from services.llm_service import LLMSelector
from domain.url_filter import URLFilter
from services.firecrawl_service import FirecrawlClient
from config import get_settings
from utils.logger import get_logger

from domain.query_builder import QueryBuilder  # إذا ما استدعيتو بعد

logger = get_logger("IntelligenceOrchestrator")
settings = get_settings()


class IntelligenceOrchestrator:
    """
    End-to-end pipeline:
    SERP -> URL Filter -> LLM (optional) -> Firecrawl -> Report
    """

    def __init__(self):
        self.serp = SerpService()
        self.llm = LLMSelector()
        self.firecrawl = FirecrawlClient(api_key=settings.firecrawl_api_key)

    # ==============================
    # Main Pipeline (Company Mode)
    # ==============================
    def run_company_mode(
        self,
        company_name: str,
        fields_to_extract: List[str],  # ديناميكي
        top_n: int = 5
    ) -> Dict:

        logger.info(f"🔎 Starting pipeline for company: {company_name}")
        print(f"🔎 Starting pipeline for company: {company_name}")

# توليد كل queries بناءً على الشركة والحقول
        query_builder = QueryBuilder(company_name, fields_to_extract)
        queries = query_builder.build_queries()

# جمع نتائج SERP لكل query
        serp_results = []
        for q in queries:
          results = self.serp.search(q)
          serp_results.extend(results)
        # 1️⃣ SERP Search
        # serp_results = self.serp.search(company_name)
        logger.info(f"✅ {len(serp_results)} SERP results discovered")
        print(f"✅ {len(serp_results)} SERP results discovered")
        print("SERP Results URLs:")
        for r in serp_results:
            print("-", r.get("link") or r.get("url"))

        # 2️⃣ URL Filtering
        filtered_urls = URLFilter.filter(
            urls=serp_results,
             company=company_name,
        )
        logger.info(f"✅ {len(filtered_urls)} URLs remain after filtering")
        print(f"✅ {len(filtered_urls)} URLs remain after filtering")
        print("Filtered URLs:")
        for u in filtered_urls:
            print("-", u.get("url"))

        # 3️⃣ Prepare dynamic prompt
        dynamic_prompt = self._build_dynamic_prompt(company_name, fields_to_extract)
        logger.info("📝 Dynamic prompt generated")
        print("📝 Dynamic prompt:")
        print(dynamic_prompt)

        # 4️⃣ LLM URL Selection with fallback
        try:
            selected_urls = self.llm.select_relevant_urls(
                company_name=company_name,
                urls=filtered_urls,
                objective_prompt=dynamic_prompt,
                # top_n=top_n
            )
            if not selected_urls:
                raise ValueError("LLM returned empty selection")
        except Exception as e:
            logger.warning(f"⚠️ LLMSelector failed: {e}. Using fallback selection.")
            print(f"⚠️ LLMSelector failed: {e}. Using fallback selection.")
            selected_urls = [
                {"url": u.get("url"), "type": "official", "reason": "fallback"}
                for u in filtered_urls[:top_n]
            ]

        logger.info(f"✅ {len(selected_urls)} URLs selected by LLM/fallback")
        print(f"✅ {len(selected_urls)} URLs selected by LLM/fallback")
        print("Selected URLs:")
        for u in selected_urls:
            print(f"- {u['url']} ({u['type']})")

        # 5️⃣ Firecrawl Extraction
        extracted_data = self.firecrawl.extract_structured_data(
    selected_urls=[u["url"] for u in selected_urls],
    fields_to_extract=fields_to_extract  # <-- ديناميكي
)
        logger.info("✅ Firecrawl extraction completed")
        print("✅ Firecrawl extraction completed")
        print("Extracted Data:")
        print(json.dumps(extracted_data, indent=2, ensure_ascii=False))

        # 6️⃣ Build Report
        report = self._build_report(
            company_name=company_name,
            extracted_data=extracted_data,
            selected_urls=selected_urls
        )

        # 7️⃣ Save Outputs
        self._save_outputs(company_name, report)
        logger.info(f"📁 Report saved for {company_name}")
        print(f"📁 Report saved for {company_name}")

        return report

    # ==============================
    # Dynamic Prompt Generator
    # ==============================
    def _build_dynamic_prompt(self, company_name: str, fields: List[str]) -> str:
        fields_str = "\n".join([f"- {field}" for field in fields])
        return f"""
You are a business intelligence analyst.

Analyze the given company websites: {company_name}

Extract verified information only for the following fields:
{fields_str}

Return data strictly following JSON schema.
If information is missing, return empty string or empty list.
Do NOT invent data.
"""

    # ==============================
    # Report Builder
    # ==============================
    def _build_report(
        self,
        company_name: str,
        extracted_data: Dict,
        selected_urls: List[Dict]
    ) -> Dict:

        return {
            "company": company_name,
            "generated_at": datetime.utcnow().isoformat(),
            "intelligence": extracted_data,
            "evidence_sources": [u["url"] for u in selected_urls]
        }

    # ==============================
    # Save Outputs
    # ==============================
    def _save_outputs(self, company_name: str, report: Dict):
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)

        safe_name = re.sub(r"[^\w\d_-]", "_", company_name)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        json_path = reports_dir / f"{safe_name}_{timestamp}.json"
        md_path = reports_dir / f"{safe_name}_{timestamp}.md"

        # Save JSON
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        # Save Markdown
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._generate_markdown(report))

        print(f"💾 Outputs saved: {json_path} & {md_path}")

    # ==============================
    # Markdown Generator
    # ==============================
    def _generate_markdown(self, report: Dict) -> str:
        md = "# Account Intelligence Report\n\n"
        md += f"## Company: {report['company']}\n"
        md += f"Generated at: {report['generated_at']}\n\n"
        md += "## Intelligence Summary\n\n"
        md += "```json\n"
        md += json.dumps(report['intelligence'], indent=2, ensure_ascii=False)
        md += "\n```\n\n"
        md += "## Evidence Sources\n"
        for url in report["evidence_sources"]:
            md += f"- {url}\n"
        return md