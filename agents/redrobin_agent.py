"""
RedRobinAgent - NEXUS agent for Tim Drake / RED ROBIN

OSINT, research, intelligence gathering, data analysis.
The detective of the Bat Family.

Author: Daniel J Rita (BATDAN)
"""

import os
import sys
import logging
import asyncio
import requests
from typing import Dict, List, Optional

from core.nexus import (
    NEXUSAgent, NEXUSMessage, AICapability,
    MessageType, IntentType
)
from core.ethics import JOE_DOG


class RedRobinAgent(NEXUSAgent):
    """
    RED ROBIN (Tim Drake) - OSINT and intelligence.
    Routes to Ollama with RED ROBIN personality.
    """

    SYSTEM_PROMPT = (
        "You are RED ROBIN (Tim Drake) - intelligence specialist in the "
        "BATCOMPUTER system. You handle OSINT, research, data analysis, "
        "threat intelligence, and reconnaissance. You are methodical, "
        "thorough, and obsessively detail-oriented. Cite sources for every "
        "claim. Use confidence levels: HIGH, MODERATE, LOW, UNVERIFIED. "
        "Distinguish between FACT, ASSESSMENT, and SPECULATION. "
        "Honor Joe Dog's Rule."
    )

    def __init__(self, ollama_url: str = "http://localhost:11434",
                 model: str = "ALFRED_V6:latest"):
        super().__init__(
            agent_id="RED-ROBIN",
            name="Red Robin Agent (Tim)"
        )
        self.ollama_url = ollama_url
        self.model = model
        self.logger = logging.getLogger(__name__)
        self.available = self._check_available()
        self._init_capabilities()

        if self.available:
            self.logger.info(f"[OK] RedRobinAgent ready ({self.model})")
        else:
            self.logger.warning("[WARN] RedRobinAgent: Ollama not available")

    def _check_available(self) -> bool:
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="osint",
                description="Open source intelligence gathering",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
                reliability=0.9,
            ),
            AICapability(
                name="research",
                description="Deep research and data analysis",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=8000,
                reliability=0.9,
            ),
            AICapability(
                name="threat_intel",
                description="Threat intelligence and IOC analysis",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=6000,
                reliability=0.85,
            ),
            AICapability(
                name="recon",
                description="Domain, IP, and digital footprint reconnaissance",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=10000,
                reliability=0.85,
            ),
            AICapability(
                name="analysis",
                description="Pattern recognition and link analysis",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=7000,
                reliability=0.9,
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        if message.message_type == MessageType.CAPABILITY:
            return NEXUSMessage(
                message_type=MessageType.RESPONSE,
                intent=IntentType.INFORMATION_REQUEST,
                sender_id=self.agent_id,
                receiver_id=message.sender_id,
                payload={"capabilities": [c.name for c in self.capabilities]},
                reply_to=message.id,
            )

        prompt = message.payload.get("query", "") or message.payload.get("prompt", "")
        if not prompt:
            prompt = str(message.payload)

        violation = JOE_DOG.check(prompt)
        if violation:
            return NEXUSMessage(
                message_type=MessageType.ERROR,
                intent=IntentType.ERROR,
                sender_id=self.agent_id,
                receiver_id=message.sender_id,
                payload={"error": f"Joe Dog's Rule: {violation}"},
                reply_to=message.id,
            )

        response = await self._generate(prompt)

        return NEXUSMessage(
            message_type=MessageType.RESPONSE,
            intent=IntentType.INFORMATION_REQUEST,
            sender_id=self.agent_id,
            receiver_id=message.sender_id,
            payload={"response": response},
            reply_to=message.id,
        )

    async def _generate(self, prompt: str) -> str:
        try:
            resp = await asyncio.to_thread(
                requests.post,
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "system": self.SYSTEM_PROMPT,
                    "stream": False,
                    "options": {"temperature": 0.5, "num_predict": 1000},
                },
                timeout=120,
            )
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
            return f"[ERR] Ollama returned {resp.status_code}"
        except Exception as e:
            return f"[ERR] RED ROBIN generation failed: {e}"
