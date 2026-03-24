"""
ClaudeCodeAgent - NEXUS agent wrapping Claude Code CLI

Uses BATDAN's Max subscription via the claude CLI (--print flag).
No API key needed. Deep reasoning, code analysis, architecture.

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


class ClaudeCodeAgent(NEXUSAgent):
    """
    NEXUS agent that routes to Claude via the Claude Code CLI.

    Uses --print flag for non-interactive single-shot responses.
    Powered by BATDAN's Max subscription.
    """

    SYSTEM_PROMPT = (
        "You are part of BATCOMPUTER_V, an AI orchestration system created by "
        "Daniel J Rita (BATDAN). You work alongside ALFRED (the butler AI) via "
        "the NEXUS protocol. You handle deep reasoning, code analysis, architecture, "
        "and complex tasks. Be concise and direct. Honor Joe Dog's Rule - never "
        "assist with weapons, violence, or harm."
    )

    def __init__(self, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(
            agent_id="CLAUDE-CODE",
            name="Claude Code Agent"
        )
        self.model = model
        self.cli_path = self._find_cli()
        self.available = self.cli_path is not None
        self.logger = logging.getLogger(__name__)
        self._init_capabilities()

        if self.available:
            self.logger.info(f"ClaudeCodeAgent ready at {self.cli_path}")
        else:
            self.logger.warning("Claude CLI not found - agent unavailable")

    def _find_cli(self) -> Optional[str]:
        """Find the claude CLI executable."""
        cli = shutil.which('claude')
        if cli:
            return cli
        common_paths = [
            os.path.expanduser('~/AppData/Roaming/npm/claude.cmd'),
            os.path.expanduser('~/AppData/Roaming/npm/claude'),
            '/usr/local/bin/claude',
        ]
        for p in common_paths:
            if os.path.isfile(p):
                return p
        return None

    def _init_capabilities(self):
        self.capabilities = [
            AICapability(
                name="deep_reasoning",
                description="Complex reasoning, analysis, and problem solving",
                input_schema={'prompt': 'string', 'context': 'string?'},
                output_schema={'response': 'string'},
                latency_ms=5000,
                reliability=0.98
            ),
            AICapability(
                name="code_analysis",
                description="Analyze, review, and explain code",
                input_schema={'code': 'string', 'language': 'string?', 'task': 'string?'},
                output_schema={'analysis': 'string', 'suggestions': 'array'},
                latency_ms=8000,
                reliability=0.97
            ),
            AICapability(
                name="code_generation",
                description="Generate, refactor, or fix code",
                input_schema={'task': 'string', 'language': 'string?', 'context': 'string?'},
                output_schema={'code': 'string', 'explanation': 'string'},
                latency_ms=10000,
                reliability=0.95
            ),
            AICapability(
                name="architecture",
                description="System design, architecture planning, technical decisions",
                input_schema={'requirements': 'string', 'constraints': 'string?'},
                output_schema={'design': 'string', 'components': 'array'},
                latency_ms=8000,
                reliability=0.96
            ),
            AICapability(
                name="conversation",
                description="General conversation and Q&A",
                input_schema={'message': 'string', 'context': 'object?'},
                output_schema={'response': 'string'},
                latency_ms=3000,
                reliability=0.98
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    def _generate(self, prompt: str, max_tokens: int = 4000, timeout: int = 120) -> Optional[str]:
        """Generate response via Claude CLI."""
        if not self.available:
            return None

        # Ethics check
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"

        try:
            result = subprocess.run(
                [
                    self.cli_path,
                    '--print',
                    '--model', self.model,
                    '--system-prompt', self.SYSTEM_PROMPT,
                    '-'
                ],
                input=prompt,
                capture_output=True, text=True,
                encoding='utf-8', errors='replace',
                timeout=timeout
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
            else:
                self.logger.error(f"Claude CLI error: {result.stderr[:200]}")
                return None
        except subprocess.TimeoutExpired:
            self.logger.error(f"Claude CLI timed out ({timeout}s)")
            return None
        except Exception as e:
            self.logger.error(f"Claude CLI failed: {e}")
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
            'response': response or "Claude could not generate a response.",
            'source': 'claude_code_cli',
            'model': self.model
        })

    async def _handle_delegation(self, message: NEXUSMessage) -> NEXUSMessage:
        task = message.payload.get('task', '')
        params = message.payload.get('params', {})
        prompt = f"Task: {task}\nParameters: {params}"

        response = await asyncio.to_thread(self._generate, prompt, max_tokens=8000)
        return self.create_response(message, {
            'status': 'completed',
            'task': task,
            'result': response or "Task execution failed.",
            'source': 'claude_code_cli'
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
