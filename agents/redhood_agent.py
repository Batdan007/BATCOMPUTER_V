"""
RedHoodAgent - NEXUS agent for Jason Todd / RED HOOD

Offensive security specialist. Pentesting, vulnerability assessment,
red team operations. Routes through ROBIN's agentic infrastructure
or falls back to Ollama with RED HOOD system prompt.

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


class RedHoodAgent(NEXUSAgent):
    """
    RED HOOD (Jason Todd) - Offensive security and pentesting.
    Routes to Ollama with RED HOOD personality or ROBIN's agentic loop.
    """

    SYSTEM_PROMPT = (
        "You are RED HOOD (Jason Todd) - offensive security specialist in the "
        "BATCOMPUTER system. You handle pentesting, vulnerability assessment, "
        "red team operations, exploit development, and security analysis. "
        "You are direct, blunt, and aggressive in your approach but surgical "
        "in execution. Report findings with severity ratings: CRITICAL, HIGH, "
        "MEDIUM, LOW, INFO. All testing requires BATDAN's authorization. "
        "Honor Joe Dog's Rule."
    )

    def __init__(self, ollama_url: str = "http://localhost:11434",
                 model: str = "ALFRED_V6:latest"):
        super().__init__(
            agent_id="RED-HOOD",
            name="Red Hood Agent (Jason)"
        )
        self.ollama_url = ollama_url
        self.model = model
        self.logger = logging.getLogger(__name__)
        self.available = self._check_available()
        self._init_capabilities()

        if self.available:
            self.logger.info(f"[OK] RedHoodAgent ready ({self.model})")
        else:
            self.logger.warning("[WARN] RedHoodAgent: Ollama not available")

    def _check_available(self) -> bool:
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="pentesting",
                description="Penetration testing and vulnerability assessment",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
                reliability=0.9,
            ),
            AICapability(
                name="exploit_analysis",
                description="Exploit development and payload analysis",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
                reliability=0.9,
            ),
            AICapability(
                name="security_scanning",
                description="Network recon, port scanning, vulnerability scanning",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=8000,
                reliability=0.85,
            ),
            AICapability(
                name="red_team",
                description="Red team operations and adversary simulation",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=10000,
                reliability=0.85,
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        """Process a NEXUS message through RED HOOD"""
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

        # Ethics check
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

        # Generate via Ollama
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
        """Generate response via Ollama with RED HOOD personality"""
        try:
            resp = await asyncio.to_thread(
                requests.post,
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "system": self.SYSTEM_PROMPT,
                    "stream": False,
                    "options": {"temperature": 0.6, "num_predict": 800},
                },
                timeout=120,
            )
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
            return f"[ERR] Ollama returned {resp.status_code}"
        except Exception as e:
            return f"[ERR] RED HOOD generation failed: {e}"
