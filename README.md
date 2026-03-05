# Account Intelligence Radar

Account Intelligence Radar is an automated pipeline that gathers structured intelligence about companies from publicly available online sources.

The system simulates how a consulting analyst would rapidly research a company by discovering relevant sources, selecting the most credible ones, extracting structured insights, and returning them in a standardized JSON format.

The goal is to provide **fast, reliable, and structured company intelligence** that can support consulting, sales intelligence, market research, or partnership evaluation.

---

# Problem Statement

When evaluating a company (for partnership, investment, or competitive analysis), analysts must manually gather information from multiple websites such as official company pages, news articles, and industry platforms.

This process is:

* Time consuming
* Inconsistent across analysts
* Difficult to scale across many companies

Account Intelligence Radar automates this workflow by combining **search APIs, intelligent filtering, LLM reasoning, and web extraction** to produce structured company insights.

---

# Key Features

* Automated company research pipeline
* Intelligent URL discovery and filtering
* LLM-based relevance selection
* Structured data extraction from websites

---

# High Level Architecture

The system is designed as a modular pipeline composed of several stages.

User Input
↓
Search Discovery (SERP API)
↓
URL Filtering Layer
↓
LLM Relevance Selection
↓
Web Extraction (Firecrawl)
↓
Structured Intelligence Output (JSON)

Each component is isolated so the pipeline can evolve without breaking other parts of the system.

---

# System Architecture

The project follows a **service-oriented modular architecture**.

Main components:

### 1. Search Discovery Layer

Responsible for discovering potential sources about a company using SerpAPI.

Output:
A list of candidate URLs related to the company.

---

### 2. URL Filtering Layer

Removes low-quality or irrelevant links such as:

* social media posts
* PDF files
* unrelated platforms
* duplicate URLs

This stage reduces noise before sending URLs to the LLM.

---

### 3. LLM URL Selection

A Large Language Model evaluates candidate pages and selects the most relevant sources for intelligence extraction.

Selection criteria include:

* official company websites
* company profile pages
* leadership or management pages
* reputable news articles

This stage improves the quality of downstream extraction.

---

### 4. Structured Extraction Layer

Selected pages are processed by Firecrawl to extract structured company intelligence using a dynamic prompt.

The system extracts fields such as:

* headquarters
* business units
* core products
* target industries
* key executives
* strategic initiatives
* investments
* ERP / AI initiatives
* supply chain updates
* data platforms
and other.....

---

### 5. Orchestration Layer

The orchestrator coordinates the entire pipeline:

* search
* filtering
* selection
* extraction
* final output generation

This component ensures the pipeline runs reliably and logs each step.

---

# Project Structure

```
account-intelligence-radar
│
├── app
│   ├── core
│   │   └── pipline.py
│   │
│   ├── services
│   │   ├── serp_service.py
│   │   ├── firecrawl_service.py
│   │   └── llm_service.py
│   │
│   ├── domain
│   │   ├── url_filter.py
│   │   └── prompt_builder.py
│   │
│   ├── config.py
│   ├── main.py
│   │   
│   │
│   └── utils
│       ├── logger.py
│       └──fields_select.py
│
│
│
├── README.md
├── .env.example
├── requirements.txt
```

---

# Installation

Clone the repository:

```
git clone https://github.com/enas-adel-hesan/Account-Intelligence-Radar.git

```

Install dependencies:

```
pip install -r requirements.txt
```

---

# Environment Configuration

Create a `.env` file based on `.env.example`.

Example configuration:

```
SERPAPI_API_KEY=
FIRECRAWL_API_KEY=
GROQ_API_KEY=
GROQ_MODEL=
```

These keys are required for:

* SerpAPI (search results)
* Firecrawl (web extraction)
* Groq LLM (reasoning and selection)

---

# Running the System

To run a company intelligence analysis:

```
python main.py
```



The system will:

1. Search for company related sources
2. Filter low quality URLs
3. Select the most relevant sources using an LLM
4. Extract structured company intelligence
5. Produce a structured JSON output

---

# Example Output

Example intelligence output:

```json
{
  "company": "Alfanar",
  "headquarters": "Riyadh, Saudi Arabia",
  "business_units": [
    "Engineering Services",
    "Manufacturing",
    "Renewable Energy"
  ],
  "core_products": [
    "Electrical equipment",
    "Energy infrastructure"
  ],
  "target_industries": [
    "Energy",
    "Infrastructure",
    "Utilities"
  ],
  "key_executives": [
    "Amer Al Ajmi - CEO"
  ],
  "recent_strategic_initiatives": [
    "Expansion into renewable energy projects",
    "Investments in data center infrastructure"
  ]
}
```

---



# Key Risks and Mitigations

### Search Noise

Search engines may return unrelated companies with similar names.

Mitigation:
A filtering and LLM selection stage validates URL relevance before extraction.

---

### LLM Hallucinations

LLMs may generate information not present in the sources.

Mitigation:
Prompts strictly instruct the model to extract only verifiable information from provided pages.

---

### API Reliability

External APIs may occasionally fail or rate-limit requests.

Mitigation:
Retry mechanisms and fallback logic are implemented to ensure system stability.

---

# Future Improvements

Potential improvements include:

* Advanced ranking model for URL relevance
* Result caching to reduce API costs
* Batch analysis of multiple companies
* Visualization dashboard for intelligence insights
* Knowledge graph linking companies, executives, and industries

---

# Use Cases

The system can support several real-world applications:

* Sales intelligence
* Market research
* Competitive analysis
* Consulting engagements
* Investment screening
* Business partnership evaluation

---

# Author

Developed as part of the **Account Intelligence Radar assignment**, simulating a real consulting deliverable.

The project demonstrates skills in:

* AI-assisted research automation
* pipeline architecture design
* API integration
* intelligent data extraction
* structured intelligence generation
