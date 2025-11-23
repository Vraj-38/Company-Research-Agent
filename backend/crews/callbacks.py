# crews/callbacks.py
from typing import Any, Dict, Callable
from crewai.agents.agent_builder.base_agent_executor_mixin import BaseAgentExecutorMixin
import asyncio

class StreamingCallback:
    """Custom callback to stream CrewAI progress"""
    
    def __init__(self, websocket):
        self.websocket = websocket
        self.loop = asyncio.get_event_loop()
    
    async def send_update(self, data: Dict[str, Any]):
        """Send update through websocket"""
        try:
            await self.websocket.send_json(data)
        except Exception as e:
            print(f"Error sending update: {e}")
    
    def on_agent_start(self, agent_name: str, task: str):
        """Called when agent starts working"""
        asyncio.create_task(self.send_update({
            "type": "agent_start",
            "agent": agent_name,
            "task": task
        }))
    
    def on_agent_thought(self, agent_name: str, thought: str):
        """Called when agent has a thought"""
        asyncio.create_task(self.send_update({
            "type": "agent_thought",
            "agent": agent_name,
            "thought": thought
        }))
    
    def on_tool_start(self, tool_name: str, input_data: str):
        """Called when tool starts executing"""
        asyncio.create_task(self.send_update({
            "type": "tool_start",
            "tool": tool_name,
            "input": input_data
        }))
    
    def on_tool_end(self, tool_name: str, output: str):
        """Called when tool finishes"""
        asyncio.create_task(self.send_update({
            "type": "tool_end",
            "tool": tool_name,
            "output": output[:200]  # Truncate long outputs
        }))
    
    def on_agent_finish(self, agent_name: str, output: str):
        """Called when agent finishes task"""
        asyncio.create_task(self.send_update({
            "type": "agent_finish",
            "agent": agent_name,
            "output": output
        }))