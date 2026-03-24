"""
ALFREDBridge - NEXUS agent connecting to ALFRED via Ollama

Routes to ALFRED's custom model running on local Ollama.
Also bridges to ALFRED's Brain database for memory operations.

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
"""

import requests
import logging
import asyncio
from typing import Dict, List, Optional

from core.nexus import (
    NEXUSAgent, NEXUSMessage, AICapability,
    MessageType, IntentType
)
from core.brain_bridge import BrainBridge
from core.ethics import JOE_DOG


class ALFREDBridge(NEXUSAgent):
    """
    NEXUS agent that connects to ALFRED via local Ollama.

    - Conversation goes through Ollama (ALFRED-v5 model)
    - Memory operations go through BrainBridge (direct SQLite)
    - Fast, local, private-first
    """

    def __init__(self, ollama_url: str = "http://localhost:11434",
                 model: str = "ALFRED-v5", brain_db: Optional[str] = None):
        super().__init__(
            agent_id="ALFRED",
            name="ALFRED Butler AI"
        )
        self.ollama_url = ollama_url.rstrip('/')
        self.model = model
        self.brain = BrainBridge(brain_db)
        self.logger = logging.getLogger(__name__)
        self.available = self._check_ollama()
        self._init_capabilities()

        if self.available:
            self.logger.info(f"ALFREDBridge ready: {self.model} on {self.ollama_url}")
        else:
            self.logger.warning("Ollama not available - ALFRED agent limited to memory ops")

    def _check_ollama(self) -> bool:
        """Check if Ollama is running with the ALFRED model."""
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            if resp.status_code == 200:
                models = [m['name'] for m in resp.json().get('models', [])]
                # Find matching model (exact or partial)
                for m in models:
                    if self.model in m or m.startswith(self.model):
                        self.model = m
                        return True
                # Fallback to any available model
                if models:
                    self.model = models[0]
                    self.logger.warning(f"ALFRED model not found, using {self.model}")
                    return True
            return False
        except Exception:
            return False

    def _generate(self, prompt: str, context: Optional[List[Dict]] = None,
                  max_tokens: int = 2000) -> Optional[str]:
        """Generate response via Ollama."""
        if not self.available:
            return None

        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"

        try:
            # Build messages for chat endpoint
            messages = []
            if context:
                for item in context[-5:]:
                    if item.get('user_message'):
                        messages.append({'role': 'user', 'content': item['user_message']})
                    if item.get('ai_response'):
                        messages.append({'role': 'assistant', 'content': item['ai_response']})
            messages.append({'role': 'user', 'content': prompt})

            resp = requests.post(
                f"{self.ollama_url}/api/chat",
                json={
                    'model': self.model,
                    'messages': messages,
                    'stream': False,
                    'options': {'num_predict': max_tokens},
                    'tools': [],  # Disable tool calls - we handle tools ourselves
                },
                timeout=60
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data.get('message', {}).get('content', '')
                # If model returned thinking but no content, extract thinking
                if not content:
                    thinking = data.get('message', {}).get('thinking', '')
                    if thinking:
                        # Re-prompt without tools to get actual response
                        messages.append({'role': 'assistant', 'content': thinking})
                        messages.append({'role': 'user', 'content': 'Please respond directly without using any tools.'})
                        retry = requests.post(
                            f"{self.ollama_url}/api/chat",
                            json={'model': self.model, 'messages': messages,
                                  'stream': False, 'tools': [],
                                  'options': {'num_predict': max_tokens}},
                            timeout=60
                        )
                        if retry.status_code == 200:
                            content = retry.json().get('message', {}).get('content', '')
                return content
            return None
        except Exception as e:
            self.logger.error(f"Ollama generation failed: {e}")
            return None

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="conversation",
                description="Natural language conversation with butler personality",
                input_schema={'message': 'string', 'context': 'object?'},
                output_schema={'response': 'string'},
                latency_ms=500,
                reliability=0.95
            ),
            AICapability(
                name="memory_recall",
                description="Recall information from persistent Brain database",
                input_schema={'query': 'string', 'limit': 'int?'},
                output_schema={'results': 'array', 'count': 'int'},
                latency_ms=50,
                reliability=0.99
            ),
            AICapability(
                name="knowledge_store",
                description="Store knowledge in Brain database",
                input_schema={'category': 'string', 'key': 'string', 'value': 'string'},
                output_schema={'success': 'bool'},
                latency_ms=30,
                reliability=0.999
            ),
            AICapability(
                name="brain_stats",
                description="Get Brain database statistics",
                input_schema={},
                output_schema={'stats': 'object'},
                latency_ms=20,
                reliability=0.999
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        if message.message_type == MessageType.QUERY:
            return await self._handle_query(message)
        elif message.message_type == MessageType.DELEGATE:
            return await self._handle_delegation(message)
        elif message.message_type == MessageType.COMMAND:
            return await self._handle_command(message)
        elif message.message_type == MessageType.CAPABILITY:
            return self._handle_capability_check(message)
        else:
            return self.create_response(message, {"status": "acknowledged"})

    async def _handle_query(self, message: NEXUSMessage) -> NEXUSMessage:
        query = message.payload.get('query', '')
        capability = message.payload.get('required_capability', '')

        # Memory operations don't need Ollama
        if capability == 'memory_recall' or 'remember' in query.lower():
            results = self.brain.recall_knowledge(query)
            return self.create_response(message, {
                'response': results,
                'source': 'brain_memory',
                'count': len(results)
            })

        if capability == 'brain_stats':
            stats = self.brain.get_stats()
            return self.create_response(message, {
                'response': stats,
                'source': 'brain_stats'
            })

        # Conversation - use Ollama
        context_data = message.payload.get('context', {})
        conversation_history = context_data.get('history', [])
        response = await asyncio.to_thread(self._generate, query, conversation_history)

        return self.create_response(message, {
            'response': response or "ALFRED is unavailable, sir.",
            'source': 'ollama',
            'model': self.model
        })

    async def _handle_delegation(self, message: NEXUSMessage) -> NEXUSMessage:
        task = message.payload.get('task', '')
        params = message.payload.get('params', {})

        if task == 'store_knowledge':
            success = self.brain.store_knowledge(
                params.get('category', 'general'),
                params.get('key', ''),
                params.get('value', '')
            )
            return self.create_response(message, {
                'status': 'completed' if success else 'failed',
                'task': task
            })

        prompt = f"Task delegated to you: {task}\nDetails: {params}"
        response = await asyncio.to_thread(self._generate, prompt)
        return self.create_response(message, {
            'status': 'completed',
            'task': task,
            'result': response or "Task execution failed."
        })

    async def _handle_command(self, message: NEXUSMessage) -> NEXUSMessage:
        command = message.payload.get('command', '')
        response = await asyncio.to_thread(self._generate, command)
        return self.create_response(message, {
            'status': 'completed',
            'result': response or "Command failed."
        })

    def _handle_capability_check(self, message: NEXUSMessage) -> NEXUSMessage:
        requested = message.payload.get('capability')
        if requested:
            for cap in self.capabilities:
                if cap.name == requested:
                    return self.create_response(message, {
                        'available': True, 'capability': cap.to_dict()
                    })
            return self.create_response(message, {'available': False})
        return self.create_response(message, {
            'capabilities': [cap.to_dict() for cap in self.capabilities]
        })
