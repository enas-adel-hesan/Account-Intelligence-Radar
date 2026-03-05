from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
 
    groq_api_key: str = Field(..., validation_alias="GROQ_API_KEY")
    groq_model: str = Field("llama3-8b-8192", validation_alias="GROQ_MODEL")
    llm_timeout_seconds: int = Field(40, validation_alias="LLM_TIMEOUT_SECONDS")

   
    serpapi_api_key: str = Field(..., validation_alias="SERPAPI_API_KEY")
    firecrawl_api_key: str = Field(..., validation_alias="FIRECRAWL_API_KEY")
    max_serp_results: int = Field(5, validation_alias="MAX_SERP_RESULTS")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache()
def get_settings() -> Settings:
    return Settings()