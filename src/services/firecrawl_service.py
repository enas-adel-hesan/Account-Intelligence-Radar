import json 
import requests
import sys
from time import sleep
from typing import List, Dict


class FirecrawlError(Exception):
    """Custom exception for Firecrawl errors"""
    pass


class FirecrawlClient:
    """Client for Firecrawl structured extraction API (v2) with dynamic fields"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.firecrawl.dev/v2/extract"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def extract_structured_data(
        self,
        selected_urls: List[str],
        fields_to_extract: List[str],  # <-- ديناميكي
        poll_interval: int = 3,
        max_attempts: int = 40
    ) -> Dict:
        """
        Submit extraction job and wait until completion.

        Args:
            selected_urls: List of URLs to extract from
            fields_to_extract: List of fields to extract (dynamic)
        Returns:
            Extracted structured JSON data
        """

        # -----------------------------
        # Build dynamic JSON template
        # -----------------------------
        json_template = {field: "" if "name" not in field.lower() and "list" not in field.lower() else [] 
                         for field in fields_to_extract}

        # Build dynamic prompt
        fields_str = "\n".join([f"- {field}" for field in fields_to_extract])
        prompt = f"""
You are a senior corporate intelligence analyst.

STRICT INSTRUCTIONS:
- Only extract information from the URLs provided.
- Prefer official pages such as "About Us", "Contact", "Leadership", "Press Releases".
- Do NOT invent information or use third-party blogs.
- Return only JSON matching this template:

{json.dumps(json_template, indent=2)}

Fields to extract:
{fields_str}
"""

        payload = {
            "urls": selected_urls,
            "prompt": prompt
        }

        # =============================
        # 1️⃣ Submit Job
        # =============================
        try:
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
        except requests.RequestException as e:
            raise FirecrawlError(f"Submission failed: {e}")

        job_info = response.json()
        job_id = job_info.get("id")
        if not job_id:
            raise FirecrawlError(f"No Job ID returned: {job_info}")

        print(f"✅ Job submitted! Job ID: {job_id}")

        # =============================
        # 2️⃣ Polling
        # =============================
        spinner = ["|", "/", "-", "\\"]
        for attempt in range(max_attempts):
            try:
                poll = requests.get(
                    f"{self.base_url}/{job_id}",
                    headers=self.headers,
                    timeout=30
                )
                poll.raise_for_status()
            except requests.RequestException as e:
                print(f"\n⚠️ Polling error: {e}")
                sleep(poll_interval)
                continue

            data = poll.json()
            status = data.get("status", "").lower()

            # =============================
            # 3️⃣ Status Handling
            # =============================
            if status == "completed":
                print("\n✅ Extraction completed")
                extracted = data.get("data", {})
                if not extracted:
                    print("⚠️ Warning: Firecrawl returned empty data")
                return extracted
            elif status in ["failed", "error"]:
                raise FirecrawlError(f"Job failed with status '{status}': {data}")

            # =============================
            # 4️⃣ Spinner
            # =============================
            sys.stdout.write(f"\r⏳ Processing... {spinner[attempt % len(spinner)]}")
            sys.stdout.flush()
            sleep(poll_interval)

        # =============================
        # 5️⃣ Timeout
        # =============================
        raise FirecrawlError(
            f"Extraction timeout after {max_attempts * poll_interval} seconds"
        )