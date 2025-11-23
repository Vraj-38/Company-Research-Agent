# models/research_state.py
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum

class ResearchPhase(str, Enum):
    """Research phases"""
    COMPANY_OVERVIEW = "company_overview"
    FINANCIALS = "financials"
    RECENT_NEWS = "recent_news"
    LEADERSHIP = "leadership"
    COMPETITORS = "competitors"
    MARKET_ANALYSIS = "market_analysis"

class ResearchStatus(str, Enum):
    """Status of research"""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    FAILED = "failed"

class PhaseResult(BaseModel):
    """Result of a research phase"""
    phase: ResearchPhase
    status: ResearchStatus = ResearchStatus.NOT_STARTED
    data: Optional[str] = None
    sources: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

class ResearchState(BaseModel):
    """State of company research"""
    
    id: Optional[str] = None
    company_name: str
    status: ResearchStatus = ResearchStatus.NOT_STARTED
    
    phases: Dict[str, PhaseResult] = Field(default_factory=dict)
    
    # Aggregated results
    summary: Optional[str] = None
    key_findings: List[str] = Field(default_factory=list)
    all_sources: List[str] = Field(default_factory=list)
    
    # Conflicts found during research
    conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Metadata
    metadata: Dict = Field(default_factory=dict)
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    class Config:
        use_enum_values = True
    
    def start_phase(self, phase: ResearchPhase):
        """Mark phase as started"""
        if phase not in self.phases:
            self.phases[phase] = PhaseResult(phase=phase)
        
        self.phases[phase].status = ResearchStatus.IN_PROGRESS
        self.phases[phase].started_at = datetime.now()
        self.status = ResearchStatus.IN_PROGRESS
        self.updated_at = datetime.now()
    
    def complete_phase(self, phase: ResearchPhase, data: str, sources: List[str] = None, 
                      confidence: float = 1.0, conflicts: List[Dict] = None):
        """Mark phase as complete"""
        if phase not in self.phases:
            self.phases[phase] = PhaseResult(phase=phase)
        
        self.phases[phase].status = ResearchStatus.COMPLETE
        self.phases[phase].data = data
        self.phases[phase].sources = sources or []
        self.phases[phase].confidence = confidence
        self.phases[phase].conflicts = conflicts or []
        self.phases[phase].completed_at = datetime.now()
        
        # Add to all sources
        if sources:
            self.all_sources.extend(sources)
            self.all_sources = list(set(self.all_sources))  # Remove duplicates
        
        # Add to conflicts
        if conflicts:
            self.conflicts.extend(conflicts)
        
        self.updated_at = datetime.now()
    
    def fail_phase(self, phase: ResearchPhase, error: str):
        """Mark phase as failed"""
        if phase not in self.phases:
            self.phases[phase] = PhaseResult(phase=phase)
        
        self.phases[phase].status = ResearchStatus.FAILED
        self.phases[phase].error = error
        self.phases[phase].completed_at = datetime.now()
        self.updated_at = datetime.now()
    
    def complete_research(self, summary: str, key_findings: List[str] = None):
        """Mark entire research as complete"""
        self.status = ResearchStatus.COMPLETE
        self.summary = summary
        self.key_findings = key_findings or []
        self.completed_at = datetime.now()
        self.updated_at = datetime.now()
    
    def get_completion_percentage(self) -> float:
        """Calculate completion percentage"""
        if not self.phases:
            return 0.0
        
        completed = sum(1 for p in self.phases.values() 
                       if p.status == ResearchStatus.COMPLETE)
        total = len(self.phases)
        
        return (completed / total * 100) if total > 0 else 0
    
    def get_phase_data(self, phase: ResearchPhase) -> Optional[str]:
        """Get data from a specific phase"""
        return self.phases.get(phase, {}).data if phase in self.phases else None
    
    def has_conflicts(self) -> bool:
        """Check if any conflicts were found"""
        return len(self.conflicts) > 0
    
    def get_completed_phases(self) -> List[ResearchPhase]:
        """Get list of completed phases"""
        return [phase for phase, result in self.phases.items() 
                if result.status == ResearchStatus.COMPLETE]
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "company_name": self.company_name,
            "status": self.status,
            "phases": {k: v.dict() for k, v in self.phases.items()},
            "summary": self.summary,
            "key_findings": self.key_findings,
            "all_sources": self.all_sources,
            "conflicts": self.conflicts,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "completion_percentage": self.get_completion_percentage()
        }
    
    def to_markdown(self) -> str:
        """Convert research to markdown format"""
        lines = [f"# Research Report: {self.company_name}\n"]
        
        if self.summary:
            lines.append(f"## Executive Summary\n{self.summary}\n")
        
        if self.key_findings:
            lines.append("## Key Findings\n")
            for finding in self.key_findings:
                lines.append(f"- {finding}")
            lines.append("")
        
        # Add phase results
        for phase, result in self.phases.items():
            if result.status == ResearchStatus.COMPLETE and result.data:
                title = phase.replace('_', ' ').title()
                lines.append(f"## {title}\n")
                lines.append(f"{result.data}\n")
                
                if result.sources:
                    lines.append("**Sources:**")
                    for source in result.sources[:5]:  # Limit to 5 sources
                        lines.append(f"- {source}")
                    lines.append("")
        
        # Add conflicts if any
        if self.conflicts:
            lines.append("## Conflicts Detected\n")
            for conflict in self.conflicts:
                lines.append(f"- **{conflict.get('topic', 'Unknown')}**: {conflict.get('description', '')}")
            lines.append("")
        
        return "\n".join(lines)