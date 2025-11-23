# services/memory_service.py
from typing import Any, Optional, List, Dict
import json
from datetime import datetime
from config.settings import settings

class MemoryService:
    """Service for managing conversation memory and state"""
    
    def __init__(self):
        # Always use in-memory storage
        from .memory_service_inmemory import get_storage_instance
        self.storage = get_storage_instance()
        self.default_ttl = settings.session_ttl
        print("✅ Using in-memory storage with background cleanup")
    
    async def connect(self):
        """No-op for in-memory (already connected)"""
        pass
    
    async def disconnect(self):
        """No-op for in-memory"""
        pass
    
    async def store(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None,
        serialize: bool = True
    ) -> bool:
        """Store data"""
        try:
            ttl = ttl or self.default_ttl
            self.storage.set(key, value, ttl)
            return True
        except Exception as e:
            print(f"Error storing: {e}")
            return False
    
    async def get(self, key: str, deserialize: bool = True) -> Optional[Any]:
        """Get data"""
        try:
            return self.storage.get(key)
        except Exception as e:
            print(f"Error getting: {e}")
            return None
    
    async def delete(self, key: str) -> bool:
        """Delete key"""
        try:
            return self.storage.delete(key)
        except Exception as e:
            print(f"Error deleting: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        return self.storage.exists(key)
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """List keys matching pattern"""
        return self.storage.keys(pattern)
    
    async def clear_session(self, session_id: str) -> bool:
        """Clear all data for a session"""
        pattern = f"{session_id}:*"
        keys = self.storage.keys(pattern)
        for key in keys:
            self.storage.delete(key)
        return True
    
    async def get_context(self, session_id: str) -> Dict[str, Any]:
        """Get session context"""
        context_key = f"{session_id}:context"
        context = self.storage.get(context_key)
        
        if context is None:
            context = {
                "session_id": session_id,
                "research_started": False,
                "research_complete": False,
                "plan_generated": False,
                "current_agent": None,
                "company_name": None,
                "conversation_history": []
            }
            self.storage.set(context_key, context, self.default_ttl)
        
        return context
    
    async def update_context(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """Update session context"""
        context = await self.get_context(session_id)
        context.update(updates)
        return await self.store(f"{session_id}:context", context)
    
    async def add_to_history(self, session_id: str, role: str, content: str) -> bool:
        """Add message to conversation history"""
        context = await self.get_context(session_id)
        
        if "conversation_history" not in context:
            context["conversation_history"] = []
        
        context["conversation_history"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        # Limit history size
        if len(context["conversation_history"]) > 50:
            context["conversation_history"] = context["conversation_history"][-50:]
        
        return await self.store(f"{session_id}:context", context)
    
    async def get_history(self, session_id: str, limit: Optional[int] = None) -> List[Dict[str, str]]:
        """Get conversation history"""
        context = await self.get_context(session_id)
        history = context.get("conversation_history", [])
        
        if limit:
            return history[-limit:]
        
        return history
    
    async def store_research_results(self, session_id: str, research_data: Any) -> bool:
        """Store research results"""
        return await self.store(f"{session_id}:research", research_data)
    
    async def get_research_results(self, session_id: str) -> Optional[Any]:
        """Get research results"""
        return await self.get(f"{session_id}:research")
    
    async def store_account_plan(self, session_id: str, plan_data: Any) -> bool:
        """Store account plan"""
        return await self.store(f"{session_id}:plan", plan_data)
    
    async def get_account_plan(self, session_id: str) -> Optional[Any]:
        """Get account plan"""
        return await self.get(f"{session_id}:plan")
    
    async def increment_counter(self, key: str, amount: int = 1) -> int:
        """Increment a counter"""
        current = self.storage.get(key) or 0
        new_value = current + amount
        self.storage.set(key, new_value)
        return new_value
    
    async def set_expiry(self, key: str, seconds: int) -> bool:
        """Set expiry time for a key"""
        value = self.storage.get(key)
        if value is not None:
            self.storage.set(key, value, seconds)
            return True
        return False
    
    async def get_ttl(self, key: str) -> int:
        """Get time-to-live for a key"""
        return -1 if self.storage.exists(key) else -2
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        return self.storage.get_stats()