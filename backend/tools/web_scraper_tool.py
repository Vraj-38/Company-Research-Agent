# tools/web_scraper_tool.py
from crewai_tools import BaseTool
from typing import Type, Optional
from pydantic import BaseModel, Field
import httpx
from bs4 import BeautifulSoup
import re

class WebScraperInput(BaseModel):
    """Input for Web Scraper"""
    url: str = Field(..., description="URL to scrape")
    max_length: int = Field(default=5000, description="Maximum content length")

class WebScraperTool(BaseTool):
    name: str = "Website Content Scraper"
    description: str = """Scrape and extract main content from websites.
    Use this to get detailed information from company websites, news articles,
    and other web pages. Extracts clean text content without ads or navigation."""
    args_schema: Type[BaseModel] = WebScraperInput
    
    def _run(self, url: str, max_length: int = 5000) -> str:
        """Scrape website content"""
        try:
            # Set headers to mimic browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            # Fetch page
            response = httpx.get(
                url, 
                headers=headers, 
                timeout=15,
                follow_redirects=True
            )
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 
                                'aside', 'iframe', 'noscript', 'form']):
                element.decompose()
            
            # Try to find main content area
            main_content = None
            
            # Common content containers
            content_selectors = [
                'article',
                'main',
                '[role="main"]',
                '.main-content',
                '#main-content',
                '.article-content',
                '.post-content',
                '.entry-content',
                '.content'
            ]
            
            for selector in content_selectors:
                main_content = soup.select_one(selector)
                if main_content:
                    break
            
            # Fallback to body if no main content found
            if not main_content:
                main_content = soup.body if soup.body else soup
            
            # Extract text
            text = main_content.get_text(separator='\n', strip=True)
            
            # Clean up text
            text = self._clean_text(text)
            
            # Add metadata
            title = soup.title.string if soup.title else "No title"
            
            # Limit length
            if len(text) > max_length:
                text = text[:max_length] + "... [truncated]"
            
            result = f"Title: {title}\n\nURL: {url}\n\nContent:\n{text}"
            
            return result
        
        except httpx.HTTPError as e:
            return f"HTTP Error scraping {url}: {str(e)}"
        except Exception as e:
            return f"Error scraping {url}: {str(e)}"
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        # Remove lines with only whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Remove very short lines (likely navigation/footer)
        lines = [line for line in lines if len(line) > 20 or line.isupper()]
        
        return '\n'.join(lines)