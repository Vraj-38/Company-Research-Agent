# crews/research_crew.py (Enhanced version)
from crewai import Crew, Process
from agents.research_agent import create_research_agent
from agents.planner_agent import create_planner_agent
from agents.editor_agent import create_editor_agent
from tasks.research_tasks import create_research_task
from tasks.planning_tasks import create_planning_task
from tasks.editing_tasks import create_editing_task
from crews.callbacks import StreamingCallback
from typing import Dict, Any, Optional
import asyncio
import json

class CompanyResearchCrew:
    """Enhanced crew with streaming support"""
    
    def __init__(self, websocket=None):
        self.research_agent = create_research_agent()
        self.planner_agent = create_planner_agent()
        self.editor_agent = create_editor_agent()
        
        self.websocket = websocket
        self.callback = StreamingCallback(websocket) if websocket else None
        
        self.research_results = None
        self.account_plan = None
    
    async def research_company(self, company_name: str):
        """Research a company with streaming updates"""
        
        await self._send_update({
            "type": "status",
            "message": f"🔍 Starting research on {company_name}...",
            "agent": "research"
        })
        
        # Create research task
        research_task = create_research_task(self.research_agent, company_name)
        
        # Create crew
        crew = Crew(
            agents=[self.research_agent],
            tasks=[research_task],
            process=Process.sequential,
            verbose=True
        )
        
        try:
            # Run in executor to not block async
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, crew.kickoff)
            
            self.research_results = str(result)
            
            await self._send_update({
                "type": "complete",
                "message": "✅ Research complete!",
                "agent": "research",
                "data": self.research_results
            })
            
            # Ask what to do next
            await self._send_update({
                "type": "question",
                "message": "Research complete! Would you like me to generate an account plan?",
                "suggested_actions": ["Generate Plan", "View Research", "Do More Research"]
            })
            
        except Exception as e:
            await self._send_update({
                "type": "error",
                "message": f"Research failed: {str(e)}",
                "agent": "research"
            })
    
    async def generate_account_plan(self, company_name: str):
        """Generate account plan with streaming"""
        
        if not self.research_results:
            await self._send_update({
                "type": "error",
                "message": "No research data available. Please research the company first."
            })
            return
        
        await self._send_update({
            "type": "status",
            "message": "📝 Generating account plan...",
            "agent": "planner"
        })
        
        # Create planning task
        planning_task = create_planning_task(
            self.planner_agent,
            self.research_results,
            company_name
        )
        
        # Create crew
        crew = Crew(
            agents=[self.planner_agent],
            tasks=[planning_task],
            process=Process.sequential,
            verbose=True
        )
        
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, crew.kickoff)
            
            self.account_plan = str(result)
            
            # Parse and send sections individually
            sections = self._parse_plan_sections(self.account_plan)
            
            for section_name, content in sections.items():
                await self._send_update({
                    "type": "section_complete",
                    "section": section_name,
                    "content": content,
                    "agent": "planner"
                })
                await asyncio.sleep(0.1)  # Small delay for better UX
            
            await self._send_update({
                "type": "complete",
                "message": "✅ Account plan generated!",
                "agent": "planner",
                "data": self.account_plan
            })
            
            await self._send_update({
                "type": "question",
                "message": "Your account plan is ready! What would you like to do?",
                "suggested_actions": ["Export to PDF", "Edit a Section", "Start Over"]
            })
            
        except Exception as e:
            await self._send_update({
                "type": "error",
                "message": f"Plan generation failed: {str(e)}",
                "agent": "planner"
            })
    
    async def edit_section(self, section_name: str, instruction: str):
        """Edit a section with streaming"""
        
        if not self.account_plan:
            await self._send_update({
                "type": "error",
                "message": "No account plan available. Please generate a plan first."
            })
            return
        
        await self._send_update({
            "type": "status",
            "message": f"✏️ Editing {section_name.replace('_', ' ')}...",
            "agent": "editor"
        })
        
        # Extract current content
        current_content = self._extract_section(self.account_plan, section_name)
        
        if not current_content:
            await self._send_update({
                "type": "error",
                "message": f"Section '{section_name}' not found in plan."
            })
            return
        
        # Create editing task
        editing_task = create_editing_task(
            self.editor_agent,
            section_name,
            current_content,
            instruction,
            self.research_results
        )
        
        # Create crew
        crew = Crew(
            agents=[self.editor_agent],
            tasks=[editing_task],
            process=Process.sequential,
            verbose=True
        )
        
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, crew.kickoff)
            
            new_content = str(result)
            
            # Update the plan
            self.account_plan = self._update_section(
                self.account_plan,
                section_name,
                new_content
            )
            
            await self._send_update({
                "type": "section_updated",
                "section": section_name,
                "content": new_content,
                "agent": "editor"
            })
            
            await self._send_update({
                "type": "complete",
                "message": f"✅ Updated {section_name.replace('_', ' ')}",
                "agent": "editor"
            })
            
        except Exception as e:
            await self._send_update({
                "type": "error",
                "message": f"Editing failed: {str(e)}",
                "agent": "editor"
            })
    
    async def full_workflow(self, company_name: str):
        """Complete workflow: research + plan"""
        
        await self._send_update({
            "type": "workflow_start",
            "message": f"🚀 Starting complete workflow for {company_name}",
            "steps": ["Research", "Generate Plan"]
        })
        
        # Research
        await self.research_company(company_name)
        
        # Small delay
        await asyncio.sleep(1)
        
        # Generate plan
        await self.generate_account_plan(company_name)
        
        await self._send_update({
            "type": "workflow_complete",
            "message": "🎉 Complete workflow finished!"
        })
    
    async def _send_update(self, data: Dict[str, Any]):
        """Send update through websocket"""
        if self.websocket:
            try:
                await self.websocket.send_json(data)
            except Exception as e:
                print(f"Error sending update: {e}")
    
    def _parse_plan_sections(self, plan_text: str) -> Dict[str, str]:
        """Parse plan into sections"""
        sections = {}
        lines = plan_text.split('\n')
        
        current_section = None
        current_content = []
        
        for line in lines:
            if line.startswith('## '):
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = line[3:].strip().lower().replace(' ', '_')
                current_content = []
            elif current_section:
                current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def _extract_section(self, plan_text: str, section_name: str) -> str:
        """Extract a section from the plan"""
        sections = self._parse_plan_sections(plan_text)
        return sections.get(section_name, "")
    
    def _update_section(self, plan_text: str, section_name: str, new_content: str) -> str:
        """Update a section in the plan"""
        sections = self._parse_plan_sections(plan_text)
        sections[section_name] = new_content
        
        # Rebuild plan
        rebuilt_plan = []
        for section, content in sections.items():
            rebuilt_plan.append(f"## {section.replace('_', ' ').title()}")
            rebuilt_plan.append(content)
            rebuilt_plan.append("")  # Empty line
        
        return '\n'.join(rebuilt_plan)
    
    def get_research_results(self) -> Optional[str]:
        """Get research results"""
        return self.research_results
    
    def get_account_plan(self) -> Optional[str]:
        """Get account plan"""
        return self.account_plan