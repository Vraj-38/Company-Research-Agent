# tasks/research_tasks.py
from crewai import Task
from typing import Dict

def create_research_task(agent, company_name: str) -> Task:
    """Create comprehensive research task"""
    
    return Task(
        description=f"""
        Conduct comprehensive research on {company_name}. Your research must cover:
        
        1. Company Overview:
           - Business model and revenue streams
           - Products and services
           - Company size and structure
           - Geographic presence
        
        2. Financial Information:
           - Latest revenue figures
           - Funding history (if applicable)
           - Growth trajectory
           - Financial health indicators
        
        3. Recent Developments:
           - News from the past 6 months
           - Product launches
           - Strategic initiatives
           - Market expansions
        
        4. Leadership Team:
           - Key executives (CEO, CTO, CFO, etc.)
           - Recent leadership changes
           - Background of key decision-makers
        
        5. Market Position:
           - Main competitors
           - Market share
           - Competitive advantages
           - Industry trends affecting the company
        
        6. Challenges and Opportunities:
           - Current business challenges
           - Growth opportunities
           - Strategic priorities
        
        Use web search to gather information from multiple sources.
        Verify conflicting information by cross-referencing sources.
        Cite all sources for major claims.
        
        If you find conflicting information, note it in your report.
        """,
        expected_output="""
        A comprehensive research report with the following structure:
        
        ## Executive Summary
        [2-3 paragraph overview]
        
        ## Company Overview
        [Detailed information with sources]
        
        ## Financial Analysis
        [Revenue, funding, growth metrics with sources]
        
        ## Recent Developments
        [News and updates from past 6 months with sources]
        
        ## Leadership Team
        [Key executives with brief backgrounds]
        
        ## Market Position & Competition
        [Competitive analysis with sources]
        
        ## Challenges & Opportunities
        [Strategic analysis]
        
        ## Sources
        [List of all sources used]
        
        ## Conflicts Detected
        [Any conflicting information found, if any]
        """,
        agent=agent
    )