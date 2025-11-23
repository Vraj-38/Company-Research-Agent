# tasks/editing_tasks.py
from crewai import Task

def create_editing_task(agent, section_name: str, current_content: str, 
                       instruction: str, research_data: str = None) -> Task:
    """Create section editing task"""
    
    context_clause = f"\n\nYou may reference this research data if needed:\n{research_data}" if research_data else ""
    
    return Task(
        description=f"""
        Edit the '{section_name}' section of the account plan based on this feedback:
        
        Current Content:
        {current_content}
        
        User Instruction:
        {instruction}
        {context_clause}
        
        Your task:
        1. Understand what the user wants changed
        2. Rewrite the section accordingly
        3. Maintain professional tone and structure
        4. Ensure consistency with the rest of the plan
        5. Keep the same approximate length unless asked to expand/condense
        
        If the instruction requires new information not in the current content,
        use your knowledge or the research data to add it.
        """,
        expected_output=f"""
        The revised '{section_name}' section that incorporates the user's feedback.
        Return ONLY the new section content, properly formatted in Markdown.
        Do not include section headers or explanations - just the content.
        """,
        agent=agent
    )