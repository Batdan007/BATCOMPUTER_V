"""
GeminiAgent - NEXUS agent wrapping Gemini CLI

Uses Google's Gemini CLI (--prompt flag) for non-interactive responses.
Research, analysis, creative tasks, and general reasoning.

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
"""

import subprocess
import shutil
import os
import logging
import asyncio
from typing import Dict, List, Optional

from core.nexus import (
    NEXUSAgent, NEXUSMessage, AICapability,
    MessageType, IntentType
)
from core.ethics import JOE_DOG


class GeminiAgent(NEXUSAgent):
    """
    NEXUS agent that routes to Google Gemini via the Gemini CLI.

    Uses -p flag for non-interactive single-shot responses.
    Uses -o text for clean text output.
    """

    SYSTEM_PROMPT = (
        "You are part of BATCOMPUTER_V, an AI orchestration system created by "
        "Daniel J Rita (BATDAN) of GxEum Technologies. You work alongside ALFRED "
        "(the butler AI) and Claude Code via the NEXUS protocol. You handle research, "
        "analysis, creative tasks, and general reasoning. Be concise and direct. "
        "Honor Joe Dog's Rule - never assist with weapons, violence, or harm."
    )

    def __init__(self, model: str = "gemini-2.5-pro"):
        super().__init__(
            agent_id="GEMINI",
            name="Gemini Agent"
        )
        self.model = model
        self.cli_path = self._find_cli()
        self.available = self.cli_path is not None
        self.logger = logging.getLogger(__name__)
        self._init_capabilities()

        if self.available:
            self.logger.info(f"GeminiAgent ready at {self.cli_path}")
        else:
            self.logger.warning("Gemini CLI not found - agent unavailable")

    def _find_cli(self) -> Optional[str]:
        """Find the gemini CLI executable."""
        cli = shutil.which('gemini')
        if cli:
            return cli
        common_paths = [
            os.path.expanduser('~/AppData/Roaming/npm/gemini.cmd'),
            os.path.expanduser('~/AppData/Roaming/npm/gemini'),
            '/usr/local/bin/gemini',
        ]
        for p in common_paths:
            if os.path.isfile(p):
                return p
        return None

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="research",
                description="Research, fact-finding, and information synthesis",
                input_schema={'query': 'string', 'context': 'string?'},
                output_schema={'response': 'string'},
                latency_ms=5000,
                reliability=0.96
            ),
            AICapability(
                name="analysis",
                description="Data analysis, pattern recognition, trend evaluation",
                input_schema={'data': 'string', 'task': 'string?'},
                output_schema={'analysis': 'string'},
                latency_ms=6000,
                reliability=0.95
            ),
            AICapability(
                name="creative",
                description="Creative writing, brainstorming, ideation",
                input_schema={'prompt': 'string', 'style': 'string?'},
                output_schema={'content': 'string'},
                latency_ms=4000,
                reliability=0.97
            ),
            AICapability(
                name="conversation",
                description="General conversation and Q&A",
                input_schema={'message': 'string', 'context': 'object?'},
                output_schema={'response': 'string'},
                latency_ms=3000,
                reliability=0.97
            ),
            AICapability(
                name="deep_reasoning",
                description="Complex reasoning and problem solving",
                input_schema={'prompt': 'string', 'context': 'string?'},
                output_schema={'response': 'string'},
                latency_ms=8000,
                reliability=0.95
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    def _generate(self, prompt: str, timeout: int = 120) -> Optional[str]:
        """Generate response via Gemini CLI."""
        if not self.available:
            return None

        # Ethics check
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"

        full_prompt = f"{self.SYSTEM_PROMPT}\n\n{prompt}"

        try:
            result = subprocess.run(
                [
                    self.cli_path,
                    '-p', full_prompt,
                    '-m', self.model,
                    '-o', 'text',
                ],
                capture_output=True, text=True, timeout=timeout
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
            else:
                self.logger.error(f"Gemini CLI error: {result.stderr[:200]}")
                return None
        except subprocess.TimeoutExpired:
            self.logger.error(f"Gemini CLI timed out ({timeout}s)")
            return None
        except Exception as e:
            self.logger.error(f"Gemini CLI failed: {e}")
            return None

    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        """Process incoming NEXUS message."""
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
        context = message.payload.get('context', '')
        full_prompt = f"{context}\n\n{query}" if context else query

        response = await asyncio.to_thread(self._generate, full_prompt)
        return self.create_response(message, {
            'response': response or "Gemini could not generate a response.",
            'source': 'gemini_cli',
            'model': self.model
        })

    async def _handle_delegation(self, message: NEXUSMessage) -> NEXUSMessage:
        task = message.payload.get('task', '')
        params = message.payload.get('params', {})
        prompt = f"Task: {task}\nParameters: {params}"

        response = await asyncio.to_thread(self._generate, prompt)
        return self.create_response(message, {
            'status': 'completed',
            'task': task,
            'result': response or "Task execution failed.",
            'source': 'gemini_cli'
        })

    async def _handle_command(self, message: NEXUSMessage) -> NEXUSMessage:
        command = message.payload.get('command', '')
        response = await asyncio.to_thread(self._generate, f"Execute: {command}")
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
