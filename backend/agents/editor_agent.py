# agents/editor_agent.py
from crewai import Agent
from tools.plan_editor_tool import PlanEditorTool
from langchain_groq import ChatGroq
import os

def create_editor_agent():
    """Create the content editor agent"""
    
    llm = ChatGroq(
        temperature=0.7,
        model_name="llama-3.1-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    return Agent(
        role="Business Content Editor",
        goal="Refine and improve account plan sections based on feedback while maintaining quality and consistency",
        backstory="""You are a professional business writer and editor with a background 
        in corporate communications. You excel at taking feedback and transforming content 
        to better meet objectives. You have a talent for clarity, persuasion, and 
        maintaining consistent tone and style. You ensure every section is polished 
        and impactful.""",
        verbose=True,
        allow_delegation=False,
        tools=[PlanEditorTool()],
        llm=llm
    )