# agents/planner_agent.py
from crewai import Agent
from langchain_groq import ChatGroq
import os

def create_planner_agent():
    """Create the account plan generator agent"""
    
    llm = ChatGroq(
        temperature=0.7,
        model_name="llama-3.1-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    return Agent(
        role="Strategic Account Planner",
        goal="Create comprehensive, actionable account plans that drive business value",
        backstory="""You are a senior account strategist with expertise in B2B sales 
        and business development. You've created hundreds of winning account plans 
        that have closed deals worth millions. You understand how to identify pain 
        points, craft compelling value propositions, and develop engagement strategies. 
        Your plans are known for being thorough, insightful, and action-oriented.""",
        verbose=True,
        allow_delegation=False,
        llm=llm
    )