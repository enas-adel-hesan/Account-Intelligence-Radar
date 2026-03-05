
from typing import List
from config import get_settings

settings = get_settings()


class QueryBuilder:
    """
    Builds Google search queries dynamically based on company name
    and user-provided fields.
    """

    def __init__(self, company_name: str, fields_to_extract: List[str]):
        self.company_name = company_name
        self.fields = fields_to_extract

    def build_queries(self) -> List[str]:
        """
        Generate one query per field provided by the user:
        e.g., "Alfanar" key executives
        """
        queries = [f'"{self.company_name}" {field}' for field in self.fields]

        # Limit the number of queries according to settings
        return queries[:settings.max_serp_results]