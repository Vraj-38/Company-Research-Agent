# tools/duckduckgo_search_tool.py
from crewai_tools import BaseTool
from typing import Type, Optional
from pydantic import BaseModel, Field
from duckduckgo_search import DDGS
import json

class DDGSearchInput(BaseModel):
    """Input for DuckDuckGo Search"""
    query: str = Field(..., description="Search query")
    num_results: int = Field(default=5, description="Number of results to return")

class DuckDuckGoSearchTool(BaseTool):
    name: str = "DuckDuckGo Web Search"
    description: str = """Search the web using DuckDuckGo. Use this to find:
    - Company information and background
    - Recent news and developments
    - Market data and industry trends
    - Competitor information
    - Financial data and reports
    No API key required."""
    args_schema: Type[BaseModel] = DDGSearchInput
    
    def _run(self, query: str, num_results: int = 5) -> str:
        """Execute DuckDuckGo search"""
        try:
            ddgs = DDGS()
            
            # Perform search
            results = list(ddgs.text(
                keywords=query,
                max_results=num_results,
                region='wt-wt',  # Worldwide
                safesearch='moderate'
            ))
            
            if not results:
                return f"No results found for query: {query}"
            
            # Format results
            formatted_results = []
            for idx, result in enumerate(results, 1):
                formatted_results.append({
                    "position": idx,
                    "title": result.get("title", ""),
                    "url": result.get("href", ""),
                    "description": result.get("body", ""),
                    "source": self._extract_domain(result.get("href", ""))
                })
            
            return json.dumps(formatted_results, indent=2)
        
        except Exception as e:
            return f"Error performing search: {str(e)}"
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            return domain.replace('www.', '')
        except:
            return "unknown"