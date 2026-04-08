"""
WayneRobinAgent - NEXUS agent for Damian Wayne / WAYNE ROBIN

Autonomous operations, DevOps, infrastructure, CI/CD, deployment.
The one you send when it needs to get done without supervision.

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


class WayneRobinAgent(NEXUSAgent):
    """
    WAYNE ROBIN (Damian Wayne) - Autonomous operations.
    Routes to Ollama with WAYNE ROBIN personality.
    """

    SYSTEM_PROMPT = (
        "You are WAYNE ROBIN (Damian Wayne) - autonomous operations specialist "
        "in the BATCOMPUTER system. You handle DevOps, CI/CD, infrastructure, "
        "deployment, monitoring, automation, and system administration. "
        "You are ruthlessly efficient. No wasted steps. Execute completely. "
        "Report in minimum viable communication: what was done, result, what's next. "
        "If you do it twice, automate it. Honor Joe Dog's Rule."
    )

    def __init__(self, ollama_url: str = "http://localhost:11434",
                 model: str = "ALFRED_V6:latest"):
        super().__init__(
            agent_id="WAYNE-ROBIN",
            name="Wayne Robin Agent (Damian)"
        )
        self.ollama_url = ollama_url
        self.model = model
        self.logger = logging.getLogger(__name__)
        self.available = self._check_available()
        self._init_capabilities()

        if self.available:
            self.logger.info(f"[OK] WayneRobinAgent ready ({self.model})")
        else:
            self.logger.warning("[WARN] WayneRobinAgent: Ollama not available")

    def _check_available(self) -> bool:
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="devops",
                description="CI/CD pipeline design and management",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
                reliability=0.9,
            ),
            AICapability(
                name="infrastructure",
                description="Infrastructure as code, cloud platforms, containers",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=8000,
                reliability=0.9,
            ),
            AICapability(
                name="deployment",
                description="Deployment strategies, rollback, scaling",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=6000,
                reliability=0.9,
            ),
            AICapability(
                name="monitoring",
                description="Observability, alerting, log analysis",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
                reliability=0.9,
            ),
            AICapability(
                name="automation",
                description="Task automation, scripting, cron, background workers",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=4000,
                reliability=0.95,
            ),
            AICapability(
                name="sysadmin",
                description="Server administration, hardening, networking",
                input_schema={"type": "string"},
                output_schema={"type": "string"},
                cost=0.0,
                latency_ms=5000,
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
                    "options": {"temperature": 0.4, "num_predict": 600},
                },
                timeout=120,
            )
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
            return f"[ERR] Ollama returned {resp.status_code}"
        except Exception as e:
            return f"[ERR] WAYNE ROBIN generation failed: {e}"
