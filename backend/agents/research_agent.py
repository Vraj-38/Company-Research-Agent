# agents/research_agent.py
from crewai import Agent
from tools.duckduckgo_search_tool import DuckDuckGoSearchTool
from tools.web_scraper_tool import WebScraperTool
from tools.hybrid_news_tool import HybridNewsTool
from tools.company_finder_tool import CompanyWebsiteFinderTool
from langchain_groq import ChatGroq
import os

def create_research_agent():
    """Create the research agent with hybrid tools"""
    
    llm = ChatGroq(
        temperature=0.7,
        model_name="llama-3.1-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    return Agent(
        role="Company Research Specialist",
        goal="Conduct comprehensive research on companies using multiple data sources",
        backstory="""You are an expert business researcher with 15 years of experience 
        in corporate intelligence. You excel at finding, synthesizing, and validating 
        information from multiple sources including web search, news APIs, and web scraping. 
        You always cross-reference data from different sources to ensure accuracy.""",
        verbose=True,
        allow_delegation=False,
        tools=[
            DuckDuckGoSearchTool(),
            WebScraperTool(),
            HybridNewsTool(),  # ← New hybrid news tool
            CompanyWebsiteFinderTool()
        ],
        llm=llm,
        max_iter=15
    )