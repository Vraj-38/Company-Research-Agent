# main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uuid
import json
import asyncio
import atexit
from typing import Dict
from crews.research_crew import CompanyResearchCrew
from services.memory_service import MemoryService
from services.memory_service_inmemory import get_storage_instance
from config.settings import settings

# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    debug=settings.debug
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Store active crews by session
active_crews: Dict[str, CompanyResearchCrew] = {}

# Global memory service
memory_service = MemoryService()

@app.on_event("startup")
async def startup_event():
    """Run on startup"""
    print("=" * 60)
    print(f"🚀 Starting {settings.api_title} v{settings.api_version}")
    print("=" * 60)
    print(f"   Environment: {settings.environment}")
    print(f"   Storage: In-Memory with background cleanup")
    print(f"   Export directory: {settings.export_directory}")
    print(f"   Session TTL: {settings.session_ttl}s")
    print("=" * 60)

@app.on_event("shutdown")
async def shutdown_event():
    """Run on shutdown"""
    print("\n🛑 Shutting down...")
    
    # Stop cleanup worker
    storage = get_storage_instance()
    storage.stop_cleanup_worker()
    
    print("✅ Cleanup complete")

# Register cleanup on exit
def cleanup_on_exit():
    """Cleanup function for normal exit"""
    storage = get_storage_instance()
    storage.stop_cleanup_worker()

atexit.register(cleanup_on_exit)

@app.post("/api/session/new")
async def create_session():
    """Create new session"""
    session_id = str(uuid.uuid4())
    return {
        "session_id": session_id,
        "created_at": json.dumps(None),  # Would use actual datetime
        "ttl": settings.session_ttl
    }

@app.websocket("/ws/chat/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket for real-time communication"""
    await websocket.accept()
    
    # Create crew with websocket for this session
    crew = CompanyResearchCrew(websocket=websocket)
    active_crews[session_id] = crew
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_message = message_data.get("message", "")
            
            # Store user message in history
            await memory_service.add_to_history(session_id, "user", user_message)
            
            # Send typing indicator
            await websocket.send_json({
                "type": "typing",
                "message": "Thinking..."
            })
            
            # Classify intent
            intent = classify_intent(user_message, crew)
            
            # Route to appropriate action
            if intent["type"] == "research":
                await crew.research_company(intent["company_name"])
            
            elif intent["type"] == "generate_plan":
                company_name = intent.get("company_name", "the researched company")
                await crew.generate_account_plan(company_name)
            
            elif intent["type"] == "full_workflow":
                await crew.full_workflow(intent["company_name"])
            
            elif intent["type"] == "edit_section":
                await crew.edit_section(intent["section_name"], intent["instruction"])
            
            elif intent["type"] == "view_research":
                research = crew.get_research_results()
                if research:
                    await websocket.send_json({
                        "type": "research_view",
                        "data": research
                    })
                else:
                    await websocket.send_json({
                        "type": "error",
                        "message": "No research data available"
                    })
            
            elif intent["type"] == "view_plan":
                plan = crew.get_account_plan()
                if plan:
                    await websocket.send_json({
                        "type": "plan_view",
                        "data": plan
                    })
                else:
                    await websocket.send_json({
                        "type": "error",
                        "message": "No account plan available"
                    })
            
            elif intent["type"] == "help":
                await websocket.send_json({
                    "type": "help",
                    "message": """I can help you with:
                    
- **Research companies**: "Research Tesla" or "Tell me about Apple Inc"
- **Generate account plans**: "Generate an account plan" or "Create a plan"
- **Complete workflow**: "Research and create plan for Microsoft"
- **Edit sections**: "Edit the executive summary to focus on AI initiatives"
- **View data**: "Show me the research" or "Show me the plan"

What would you like to do?""",
                    "suggested_actions": [
                        "Research Tesla",
                        "Research and create plan for Apple",
                        "Show me examples"
                    ]
                })
            
            else:
                await websocket.send_json({
                    "type": "response",
                    "message": f"I'm not sure what you want me to do. Try asking me to research a company or generate an account plan. Type 'help' for more options."
                })
            
            # Send done signal
            await websocket.send_json({"type": "done"})
            
    except WebSocketDisconnect:
        print(f"Client {session_id} disconnected")
        if session_id in active_crews:
            del active_crews[session_id]
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": f"An error occurred: {str(e)}"
        })

def classify_intent(message: str, crew: CompanyResearchCrew) -> Dict:
    """Classify user intent"""
    message_lower = message.lower()
    
    # Help
    if any(word in message_lower for word in ["help", "what can you do", "how do i"]):
        return {"type": "help"}
    
    # View research
    if any(phrase in message_lower for phrase in ["show research", "view research", "see research"]):
        return {"type": "view_research"}
    
    # View plan
    if any(phrase in message_lower for phrase in ["show plan", "view plan", "see plan", "show me the plan"]):
        return {"type": "view_plan"}
    
    # Full workflow
    if "research and" in message_lower and ("plan" in message_lower or "create" in message_lower):
        company_name = extract_company_name(message)
        return {
            "type": "full_workflow",
            "company_name": company_name
        }
    
    # Research only
    if any(word in message_lower for word in ["research", "find out about", "tell me about", "investigate", "analyze"]):
        company_name = extract_company_name(message)
        return {
            "type": "research",
            "company_name": company_name
        }
    
    # Generate plan
    if any(phrase in message_lower for phrase in ["generate", "create plan", "make plan", "account plan"]):
        if crew.research_results:
            return {"type": "generate_plan"}
        else:
            return {
                "type": "error_response",
                "message": "Please research a company first before generating a plan."
            }
    
    # Edit section
    if any(word in message_lower for word in ["edit", "update", "change", "rewrite", "modify"]):
        sections = [
            "executive_summary", "company_overview", "key_stakeholders",
            "business_challenges", "value_proposition", "competitive_landscape",
            "engagement_strategy", "next_steps"
        ]
        
        section_name = None
        for section in sections:
            if section.replace("_", " ") in message_lower:
                section_name = section
                break
        
        if not section_name:
            if "summary" in message_lower:
                section_name = "executive_summary"
            elif "challenge" in message_lower:
                section_name = "business_challenges"
            elif "value" in message_lower:
                section_name = "value_proposition"
            else:
                section_name = "executive_summary"
        
        return {
            "type": "edit_section",
            "section_name": section_name,
            "instruction": message
        }
    
    return {"type": "unknown"}

def extract_company_name(message: str) -> str:
    """Extract company name from message"""
    remove_words = [
        "research", "tell me about", "find out about", "investigate",
        "analyze", "and create", "plan for", "generate", "create",
        "about", "the company", "please", "can you"
    ]
    
    cleaned = message
    for word in remove_words:
        cleaned = cleaned.replace(word, "")
    
    words = cleaned.split()
    capitalized = [w.strip() for w in words if w and (w[0].isupper() or w in ["Inc", "Corp", "LLC", "Ltd"])]
    
    if capitalized:
        return " ".join(capitalized)
    
    return cleaned.strip()

@app.get("/api/session/{session_id}/plan")
async def get_plan(session_id: str):
    """Get current account plan"""
    if session_id not in active_crews:
        raise HTTPException(status_code=404, detail="Session not found")
    
    crew = active_crews[session_id]
    plan = crew.get_account_plan()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No plan generated yet")
    
    return {"plan": plan}

@app.get("/api/session/{session_id}/research")
async def get_research(session_id: str):
    """Get research results"""
    if session_id not in active_crews:
        raise HTTPException(status_code=404, detail="Session not found")
    
    crew = active_crews[session_id]
    research = crew.get_research_results()
    
    if not research:
        raise HTTPException(status_code=404, detail="No research conducted yet")
    
    return {"research": research}

@app.post("/api/session/{session_id}/export")
async def export_plan(session_id: str, format: str = "pdf"):
    """Export account plan to PDF or DOCX"""
    if session_id not in active_crews:
        raise HTTPException(status_code=404, detail="Session not found")
    
    crew = active_crews[session_id]
    plan = crew.get_account_plan()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No plan to export")
    
    if format == "pdf":
        from services.export_service import ExportService
        export_service = ExportService()
        filename = f"{settings.export_directory}/account_plan_{session_id}.pdf"
        export_service.export_to_pdf(plan, filename)
        
        return FileResponse(
            filename,
            media_type="application/pdf",
            filename="account_plan.pdf"
        )
    
    elif format == "docx":
        from services.export_service import ExportService
        export_service = ExportService()
        filename = f"{settings.export_directory}/account_plan_{session_id}.docx"
        export_service.export_to_docx(plan, filename)
        
        return FileResponse(
            filename,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename="account_plan.docx"
        )
    
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'pdf' or 'docx'")

@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete session"""
    # Clear from active crews
    if session_id in active_crews:
        del active_crews[session_id]
    
    # Clear from memory
    await memory_service.clear_session(session_id)
    
    return {"message": "Session deleted"}

@app.get("/api/stats")
async def get_stats():
    """Get storage statistics"""
    stats = memory_service.get_stats()
    return {
        "storage": stats,
        "active_sessions": len(active_crews),
        "uptime": "N/A"  # Could track actual uptime
    }

@app.get("/api/health")
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "active_sessions": len(active_crews),
        "framework": "CrewAI",
        "storage": "In-Memory"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower()
    )