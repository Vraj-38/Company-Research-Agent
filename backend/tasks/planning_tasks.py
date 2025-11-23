# tasks/planning_tasks.py
from crewai import Task

def create_planning_task(agent, research_output: str, company_name: str) -> Task:
    """Create account plan generation task"""
    
    return Task(
        description=f"""
        Based on the research conducted, create a comprehensive account plan for {company_name}.
        
        Research Data:
        {research_output}
        
        Your account plan must include these sections:
        
        1. Executive Summary
           - Brief overview of the opportunity
           - Key takeaways
           - Recommended approach
        
        2. Company Overview
           - Who they are
           - What they do
           - Their market position
        
        3. Key Stakeholders
           - Decision-makers and influencers
           - Their roles and priorities
           - How to reach them
        
        4. Business Challenges
           - Top 3-5 challenges they're facing
           - Impact of each challenge
           - Why these matter
        
        5. Value Proposition
           - How we can help
           - Specific solutions for their challenges
           - Expected outcomes and ROI
        
        6. Competitive Landscape
           - Their main competitors
           - How they differentiate
           - Competitive threats and opportunities
        
        7. Engagement Strategy
           - Recommended approach
           - Key messaging
           - Stakeholder mapping
           - Timeline and milestones
        
        8. Next Steps
           - Immediate actions
           - Short-term goals (30-60 days)
           - Long-term strategy
        
        Make the plan:
        - Specific and actionable
        - Data-driven (use facts from research)
        - Professionally written
        - Persuasive but realistic
        - Well-structured with clear sections
        """,
        expected_output="""
        A complete account plan document with all 8 sections fully developed.
        Each section should be 2-4 paragraphs (except Next Steps which can be a list).
        Use professional business language.
        Include specific data points and examples from the research.
        Format in Markdown for easy reading.
        """,
        agent=agent,
        context=[research_output]  # This makes research output available
    )