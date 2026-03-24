"""
Ollama Fallback Agent - Uses r1-1776 or other large models

When ALFRED-v5 can't handle complexity and Claude CLI is unavailable,
fall back to larger local models like DeepSeek R1 (r1-1776).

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
from core.ethics import JOE_DOG


class OllamaFallbackAgent(NEXUSAgent):
    """
    Fallback NEXUS agent using larger Ollama models.

    Priority: r1-1776 > mixtral:8x7b > gpt-oss:120b-cloud > gpt-oss:20b
    """

    MODEL_PRIORITY = [
        "r1-1776",
        "mixtral:8x7b",
        "gpt-oss:120b-cloud",
        "gpt-oss:20b-cloud",
        "gpt-oss:20b",
        "mistral",
    ]

    def __init__(self, ollama_url: str = "http://localhost:11434"):
        super().__init__(
            agent_id="OLLAMA-FALLBACK",
            name="Ollama Fallback (Large Models)"
        )
        self.ollama_url = ollama_url.rstrip('/')
        self.logger = logging.getLogger(__name__)
        self.model = None
        self.available = self._find_best_model()
        self._init_capabilities()

    def _find_best_model(self) -> bool:
        """Find the best available large model."""
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            if resp.status_code != 200:
                return False
            available = [m['name'] for m in resp.json().get('models', [])]
            for preferred in self.MODEL_PRIORITY:
                for model in available:
                    if preferred in model or model.startswith(preferred):
                        self.model = model
                        self.logger.info(f"Ollama fallback: {self.model}")
                        return True
            return False
        except Exception:
            return False

    def _generate(self, prompt: str, max_tokens: int = 4000) -> Optional[str]:
        if not self.available:
            return None
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"
        try:
            resp = requests.post(
                f"{self.ollama_url}/api/chat",
                json={
                    'model': self.model,
                    'messages': [{'role': 'user', 'content': prompt}],
                    'stream': False,
                    'options': {'num_predict': max_tokens}
                },
                timeout=120
            )
            if resp.status_code == 200:
                return resp.json().get('message', {}).get('content', '')
            return None
        except Exception as e:
            self.logger.error(f"Ollama fallback failed: {e}")
            return None

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="deep_reasoning",
                description="Deep reasoning via large local model",
                input_schema={'prompt': 'string'},
                output_schema={'response': 'string'},
                latency_ms=15000,
                reliability=0.90
            ),
            AICapability(
                name="conversation",
                description="Conversation via large local model",
                input_schema={'message': 'string'},
                output_schema={'response': 'string'},
                latency_ms=5000,
                reliability=0.92
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        query = message.payload.get('query', message.payload.get('task', ''))
        params = message.payload.get('params', {})
        prompt = f"{query}\n{params}" if params else query

        response = await asyncio.to_thread(self._generate, prompt)
        return self.create_response(message, {
            'response': response or "Fallback model unavailable.",
            'source': 'ollama_fallback',
            'model': self.model
        })
