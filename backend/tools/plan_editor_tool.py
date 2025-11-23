# tools/plan_editor_tool.py
from crewai_tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field
import json

class PlanEditorInput(BaseModel):
    """Input for PlanEditorTool"""
    section_name: str = Field(..., description="Section to edit")
    current_content: str = Field(..., description="Current section content")
    instruction: str = Field(..., description="How to edit the section")

class PlanEditorTool(BaseTool):
    name: str = "Account Plan Editor"
    description: str = "Edit specific sections of account plans based on feedback"
    args_schema: Type[BaseModel] = PlanEditorInput
    
    def _run(self, section_name: str, current_content: str, instruction: str) -> str:
        """Edit account plan section"""
        # This tool provides context to the LLM
        # The actual editing happens through the agent's LLM
        return f"""
        Section: {section_name}
        Current Content: {current_content}
        Edit Instruction: {instruction}
        
        Please rewrite this section according to the instruction.
        """