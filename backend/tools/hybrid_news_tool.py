# tools/hybrid_news_tool.py
from crewai_tools import BaseTool
from typing import Type, List, Dict, Optional
from pydantic import BaseModel, Field
import httpx
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime

class HybridNewsInput(BaseModel):
    """Input for Hybrid News Tool"""
    company_name: str = Field(..., description="Company name to search news for")
    max_articles: int = Field(default=10, description="Maximum number of articles")

class HybridNewsTool(BaseTool):
    name: str = "Hybrid News Search"
    description: str = """Search for recent news about companies using both NewsAPI 
    and web scraping. Provides comprehensive news coverage with structured data 
    including headlines, sources, dates, and article links."""
    args_schema: Type[BaseModel] = HybridNewsInput
    
    def _run(self, company_name: str, max_articles: int = 10) -> str:
        """Fetch news from multiple sources"""
        
        all_articles = []
        
        # Try NewsAPI first (if key available)
        newsapi_articles = self._fetch_from_newsapi(company_name, max_articles)
        if newsapi_articles:
            all_articles.extend(newsapi_articles)
        
        # If we need more articles or NewsAPI failed, scrape Google News
        remaining = max_articles - len(all_articles)
        if remaining > 0:
            scraped_articles = self._scrape_google_news(company_name, remaining)
            all_articles.extend(scraped_articles)
        
        # Remove duplicates (by title similarity)
        all_articles = self._remove_duplicates(all_articles)
        
        # Sort by date (most recent first)
        all_articles = self._sort_by_date(all_articles)
        
        # Limit to max_articles
        all_articles = all_articles[:max_articles]
        
        if not all_articles:
            return f"No recent news found for {company_name}"
        
        # Format results
        result = {
            "company": company_name,
            "total_articles": len(all_articles),
            "articles": all_articles,
            "sources_used": self._get_sources_used(all_articles),
            "fetched_at": datetime.now().isoformat()
        }
        
        return json.dumps(result, indent=2)
    
    def _fetch_from_newsapi(self, company_name: str, max_articles: int) -> List[Dict]:
        """Fetch news from NewsAPI"""
        api_key = os.getenv("NEWS_API_KEY")
        
        if not api_key:
            return []
        
        try:
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": company_name,
                "apiKey": api_key,
                "pageSize": max_articles,
                "sortBy": "publishedAt",
                "language": "en"
            }
            
            response = httpx.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            articles = []
            for article in data.get("articles", []):
                articles.append({
                    "title": article.get("title", ""),
                    "source": article.get("source", {}).get("name", "Unknown"),
                    "published": article.get("publishedAt", ""),
                    "url": article.get("url", ""),
                    "description": article.get("description", ""),
                    "author": article.get("author", ""),
                    "data_source": "NewsAPI"
                })
            
            return articles
        
        except Exception as e:
            print(f"NewsAPI error: {e}")
            return []
    
    def _scrape_google_news(self, company_name: str, max_articles: int) -> List[Dict]:
        """Scrape Google News as fallback"""
        try:
            query = company_name.replace(' ', '+')
            url = f"https://news.google.com/search?q={query}&hl=en-US&gl=US&ceid=US:en"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            response = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            articles = []
            article_elements = soup.find_all('article')[:max_articles]
            
            for article in article_elements:
                try:
                    title_elem = article.find('a', class_='gPFEn')
                    if not title_elem:
                        title_elem = article.find('a')
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    
                    link = title_elem.get('href', '')
                    if link.startswith('./'):
                        link = 'https://news.google.com' + link[1:]
                    
                    source_elem = article.find('a', class_='wEwyrc')
                    source = source_elem.get_text(strip=True) if source_elem else "Unknown"
                    
                    time_elem = article.find('time')
                    pub_time = time_elem.get_text(strip=True) if time_elem else "Unknown"
                    
                    snippet_elem = article.find('span', class_='xBbh9')
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                    
                    articles.append({
                        "title": title,
                        "source": source,
                        "published": pub_time,
                        "url": link,
                        "description": snippet,
                        "author": "",
                        "data_source": "Google News Scraping"
                    })
                
                except Exception as e:
                    continue
            
            return articles
        
        except Exception as e:
            print(f"Google News scraping error: {e}")
            return []
    
    def _remove_duplicates(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles based on title similarity"""
        seen_titles = set()
        unique_articles = []
        
        for article in articles:
            title = article.get("title", "").lower().strip()
            
            # Simple deduplication by checking if similar title exists
            title_key = ''.join(c for c in title if c.isalnum())[:50]
            
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_articles.append(article)
        
        return unique_articles
    
    def _sort_by_date(self, articles: List[Dict]) -> List[Dict]:
        """Sort articles by publication date"""
        def get_sort_key(article):
            published = article.get("published", "")
            
            # Try to parse ISO format (from NewsAPI)
            try:
                return datetime.fromisoformat(published.replace('Z', '+00:00'))
            except:
                # For relative times from Google News, put them at the top
                if "ago" in published.lower():
                    return datetime.now()
                return datetime.min
        
        return sorted(articles, key=get_sort_key, reverse=True)
    
    def _get_sources_used(self, articles: List[Dict]) -> Dict[str, int]:
        """Get count of articles from each source"""
        sources = {}
        for article in articles:
            data_source = article.get("data_source", "Unknown")
            sources[data_source] = sources.get(data_source, 0) + 1
        return sources