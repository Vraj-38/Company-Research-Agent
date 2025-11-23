# models/account_plan.py
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum

class PlanStatus(str, Enum):
    """Status of account plan"""
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    APPROVED = "approved"

class AccountPlan(BaseModel):
    """Account Plan model"""
    
    id: Optional[str] = None
    company_name: str
    status: PlanStatus = PlanStatus.DRAFT
    template: str = "standard"
    
    sections: Dict[str, str] = Field(default_factory=lambda: {
        "executive_summary": "",
        "company_overview": "",
        "key_stakeholders": "",
        "business_challenges": "",
        "value_proposition": "",
        "competitive_landscape": "",
        "engagement_strategy": "",
        "next_steps": ""
    })
    
    metadata: Dict = Field(default_factory=dict)
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    research_id: Optional[str] = None
    
    class Config:
        use_enum_values = True
    
    def get_section(self, section_name: str) -> Optional[str]:
        """Get a specific section"""
        return self.sections.get(section_name)
    
    def update_section(self, section_name: str, content: str):
        """Update a specific section"""
        if section_name in self.sections:
            self.sections[section_name] = content
            self.updated_at = datetime.now()
            return True
        return False
    
    def add_custom_section(self, section_name: str, content: str):
        """Add a custom section"""
        self.sections[section_name] = content
        self.updated_at = datetime.now()
    
    def get_completion_percentage(self) -> float:
        """Calculate completion percentage"""
        total_sections = len(self.sections)
        completed_sections = sum(1 for content in self.sections.values() if content.strip())
        return (completed_sections / total_sections * 100) if total_sections > 0 else 0
    
    def is_complete(self) -> bool:
        """Check if all sections are filled"""
        return all(content.strip() for content in self.sections.values())
    
    def to_markdown(self) -> str:
        """Convert plan to markdown format"""
        lines = [f"# Account Plan: {self.company_name}\n"]
        
        for section_name, content in self.sections.items():
            if content.strip():
                title = section_name.replace('_', ' ').title()
                lines.append(f"## {title}\n")
                lines.append(f"{content}\n")
        
        return "\n".join(lines)
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "company_name": self.company_name,
            "status": self.status,
            "template": self.template,
            "sections": self.sections,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "research_id": self.research_id,
            "completion_percentage": self.get_completion_percentage()
        }