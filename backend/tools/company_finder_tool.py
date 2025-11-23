# tools/company_finder_tool.py
from crewai_tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field
from duckduckgo_search import DDGS

class CompanyFinderInput(BaseModel):
    """Input for Company Website Finder"""
    company_name: str = Field(..., description="Company name")

class CompanyWebsiteFinderTool(BaseTool):
    name: str = "Company Website Finder"
    description: str = """Find the official website of a company.
    Use this first when researching a new company to get their official domain."""
    args_schema: Type[BaseModel] = CompanyFinderInput
    
    def _run(self, company_name: str) -> str:
        """Find company website"""
        try:
            ddgs = DDGS()
            
            # Search for company
            query = f"{company_name} official website"
            results = list(ddgs.text(query, max_results=5))
            
            if not results:
                return f"Could not find website for {company_name}"
            
            # Usually the first result is the official website
            official_site = results[0]
            
            return f"""
Company: {company_name}
Official Website: {official_site.get('href', 'Not found')}
Description: {official_site.get('body', 'No description')}

Other relevant links:
{self._format_additional_links(results[1:4])}
"""
        
        except Exception as e:
            return f"Error finding company website: {str(e)}"
    
    def _format_additional_links(self, results):
        """Format additional links"""
        links = []
        for r in results:
            links.append(f"- {r.get('title')}: {r.get('href')}")
        return '\n'.join(links)