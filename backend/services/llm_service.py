# services/llm_service.py
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from typing import List, Dict, Optional, Any, AsyncGenerator
import os
from config.settings import settings
import json

class LLMService:
    """Service for interacting with LLM"""
    
    def __init__(self, model_name: Optional[str] = None, temperature: Optional[float] = None):
        self.model_name = model_name or settings.llm_model
        self.temperature = temperature or settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        
        # Initialize Groq client
        self.llm = ChatGroq(
            model=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            api_key=settings.groq_api_key
        )
    
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        stream: bool = False,
        **kwargs
    ) -> str:
        """
        Generate chat completion
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            **kwargs: Additional arguments for the LLM
        
        Returns:
            Generated text response
        """
        # Convert to LangChain message format
        lc_messages = self._convert_messages(messages)
        
        try:
            if stream:
                # Streaming response
                response_text = ""
                async for chunk in self.llm.astream(lc_messages):
                    if hasattr(chunk, 'content'):
                        response_text += chunk.content
                return response_text
            else:
                # Non-streaming response
                response = await self.llm.ainvoke(lc_messages, **kwargs)
                return response.content
        
        except Exception as e:
            print(f"LLM Error: {e}")
            raise
    
    async def chat_completion_stream(
        self, 
        messages: List[Dict[str, str]], 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion
        
        Args:
            messages: List of message dicts
            **kwargs: Additional arguments
        
        Yields:
            Text chunks as they're generated
        """
        lc_messages = self._convert_messages(messages)
        
        try:
            async for chunk in self.llm.astream(lc_messages, **kwargs):
                if hasattr(chunk, 'content'):
                    yield chunk.content
        except Exception as e:
            print(f"LLM Streaming Error: {e}")
            raise
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List:
        """Convert message dicts to LangChain message objects"""
        lc_messages = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))
            else:  # user or any other role
                lc_messages.append(HumanMessage(content=content))
        
        return lc_messages
    
    async def generate_json(
        self, 
        messages: List[Dict[str, str]], 
        schema: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Generate JSON response
        
        Args:
            messages: List of message dicts
            schema: Optional JSON schema for validation
        
        Returns:
            Parsed JSON object
        """
        # Add instruction to return JSON
        system_msg = {
            "role": "system",
            "content": "You must respond ONLY with valid JSON. Do not include any other text, markdown formatting, or code blocks."
        }
        
        if schema:
            system_msg["content"] += f"\n\nFollow this JSON schema: {json.dumps(schema)}"
        
        messages = [system_msg] + messages
        
        response = await self.chat_completion(messages)
        
        # Clean response (remove markdown code blocks if present)
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON: {response}")
            raise ValueError(f"LLM did not return valid JSON: {e}")
    
    async def classify_text(
        self, 
        text: str, 
        categories: List[str], 
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Classify text into categories
        
        Args:
            text: Text to classify
            categories: List of possible categories
            context: Optional context for classification
        
        Returns:
            Dict with 'category' and 'confidence'
        """
        prompt = f"""
        Classify the following text into one of these categories: {', '.join(categories)}
        
        {"Context: " + context if context else ""}
        
        Text: {text}
        
        Respond with JSON in this format:
        {{
            "category": "selected_category",
            "confidence": 0.95,
            "reasoning": "brief explanation"
        }}
        """
        
        messages = [{"role": "user", "content": prompt}]
        return await self.generate_json(messages)
    
    async def extract_entities(
        self, 
        text: str, 
        entity_types: List[str]
    ) -> Dict[str, List[str]]:
        """
        Extract named entities from text
        
        Args:
            text: Text to analyze
            entity_types: Types of entities to extract (e.g., ['company', 'person', 'date'])
        
        Returns:
            Dict mapping entity types to lists of found entities
        """
        prompt = f"""
        Extract the following types of entities from the text: {', '.join(entity_types)}
        
        Text: {text}
        
        Respond with JSON in this format:
        {{
            "entity_type1": ["entity1", "entity2"],
            "entity_type2": ["entity3"]
        }}
        """
        
        messages = [{"role": "user", "content": prompt}]
        return await self.generate_json(messages)
    
    async def summarize(
        self, 
        text: str, 
        max_length: Optional[int] = None,
        style: str = "concise"
    ) -> str:
        """
        Summarize text
        
        Args:
            text: Text to summarize
            max_length: Maximum length in words
            style: Summary style (concise, detailed, bullet_points)
        
        Returns:
            Summary text
        """
        length_instruction = f"in no more than {max_length} words" if max_length else ""
        
        style_instructions = {
            "concise": "Create a brief, concise summary",
            "detailed": "Create a comprehensive, detailed summary",
            "bullet_points": "Create a summary in bullet point format"
        }
        
        instruction = style_instructions.get(style, style_instructions["concise"])
        
        prompt = f"""
        {instruction} {length_instruction} of the following text:
        
        {text}
        """
        
        messages = [{"role": "user", "content": prompt}]
        return await self.chat_completion(messages)
    
    def get_token_count(self, text: str) -> int:
        """
        Estimate token count for text
        
        Args:
            text: Text to count tokens for
        
        Returns:
            Estimated token count
        """
        # Rough estimation: 1 token ≈ 4 characters
        return len(text) // 4
    
    async def batch_completion(
        self, 
        prompts: List[str], 
        system_message: Optional[str] = None
    ) -> List[str]:
        """
        Process multiple prompts in batch
        
        Args:
            prompts: List of prompts
            system_message: Optional system message for all prompts
        
        Returns:
            List of responses
        """
        import asyncio
        
        tasks = []
        for prompt in prompts:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            tasks.append(self.chat_completion(messages))
        
        return await asyncio.gather(*tasks)