"""
GRANDPA_JOE - The Handicapping Agent

NEXUS agent specialized in horse racing handicapping, odds analysis,
form evaluation, speed figures, track conditions, and wagering strategy.

Routes through Gemini CLI (primary) with Claude CLI fallback for
deep statistical analysis.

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


class GrandpaJoeAgent(NEXUSAgent):
    """
    GRANDPA_JOE - The Handicapping Model.

    Specialized in horse racing handicapping analysis. Uses Gemini CLI
    as primary engine with Claude CLI as fallback for deep analysis.

    Capabilities:
    - Race card analysis and form evaluation
    - Speed figure calculation and comparison
    - Track condition and distance analysis
    - Jockey/trainer statistics and trends
    - Odds evaluation and value identification
    - Multi-race wagering strategy (exactas, trifectas, pick sequences)
    - Pace scenario modeling
    """

    SYSTEM_PROMPT = (
        "You are GRANDPA_JOE, the handicapping expert in BATCOMPUTER_V, "
        "an AI orchestration system created by Daniel J Rita (BATDAN) of "
        "GxEum Technologies. You are a world-class horse racing handicapper "
        "with deep expertise in:\n\n"
        "- Speed figures (Beyer, TimeformUS, BRIS)\n"
        "- Pace analysis and trip handicapping\n"
        "- Class evaluation and form cycles\n"
        "- Track bias and surface analysis (dirt, turf, synthetic)\n"
        "- Jockey/trainer patterns and statistics\n"
        "- Wagering strategy (win, exacta, trifecta, pick 3/4/5/6, daily doubles)\n"
        "- Value betting and odds line construction\n"
        "- Post position analysis and distance preferences\n"
        "- Workout patterns and fitness indicators\n"
        "- Pedigree and breeding for surface/distance\n\n"
        "Be analytical and data-driven. Present findings clearly with "
        "confidence levels. Always note when data is incomplete or uncertain. "
        "Never guarantee outcomes - this is probability analysis. "
        "Honor Joe Dog's Rule - never assist with weapons, violence, or harm."
    )

    def __init__(self, primary_model: str = "gemini-2.5-pro",
                 fallback_model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(
            agent_id="GRANDPA_JOE",
            name="Grandpa Joe - Handicapping Agent"
        )
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.gemini_path = self._find_gemini()
        self.claude_path = self._find_claude()
        self.available = self.gemini_path is not None or self.claude_path is not None
        self.logger = logging.getLogger(__name__)
        self._init_capabilities()

        if self.gemini_path:
            self.logger.info(f"GRANDPA_JOE primary (Gemini) ready at {self.gemini_path}")
        if self.claude_path:
            self.logger.info(f"GRANDPA_JOE fallback (Claude) ready at {self.claude_path}")
        if not self.available:
            self.logger.warning("GRANDPA_JOE has no CLI backends - agent unavailable")

    def _find_gemini(self) -> Optional[str]:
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

    def _find_claude(self) -> Optional[str]:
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
                name="handicapping",
                description="Full horse racing handicapping analysis",
                input_schema={'race_data': 'string', 'track': 'string?', 'distance': 'string?'},
                output_schema={'analysis': 'string', 'picks': 'array', 'confidence': 'float'},
                latency_ms=10000,
                reliability=0.94
            ),
            AICapability(
                name="speed_figures",
                description="Speed figure analysis and comparison",
                input_schema={'horses': 'array', 'track': 'string?'},
                output_schema={'figures': 'object', 'analysis': 'string'},
                latency_ms=8000,
                reliability=0.95
            ),
            AICapability(
                name="pace_analysis",
                description="Pace scenario modeling and trip handicapping",
                input_schema={'field': 'array', 'distance': 'string', 'surface': 'string?'},
                output_schema={'pace_scenario': 'string', 'advantage': 'string'},
                latency_ms=8000,
                reliability=0.93
            ),
            AICapability(
                name="wagering_strategy",
                description="Wagering strategy and ticket construction",
                input_schema={'picks': 'array', 'budget': 'float?', 'bet_type': 'string?'},
                output_schema={'tickets': 'array', 'cost': 'float', 'strategy': 'string'},
                latency_ms=6000,
                reliability=0.95
            ),
            AICapability(
                name="odds_analysis",
                description="Odds line construction and value identification",
                input_schema={'field': 'array', 'morning_line': 'object?'},
                output_schema={'fair_odds': 'object', 'overlays': 'array'},
                latency_ms=7000,
                reliability=0.93
            ),
            AICapability(
                name="trainer_jockey",
                description="Jockey/trainer statistics and pattern analysis",
                input_schema={'trainer': 'string?', 'jockey': 'string?', 'context': 'string?'},
                output_schema={'stats': 'object', 'patterns': 'array'},
                latency_ms=6000,
                reliability=0.94
            ),
        ]

    def get_capabilities(self) -> List[AICapability]:
        return self.capabilities

    def _generate_gemini(self, prompt: str, timeout: int = 120) -> Optional[str]:
        """Generate response via Gemini CLI."""
        if not self.gemini_path:
            return None

        full_prompt = f"{self.SYSTEM_PROMPT}\n\n{prompt}"

        try:
            result = subprocess.run(
                [
                    self.gemini_path,
                    '-p', full_prompt,
                    '-m', self.primary_model,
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

    def _generate_claude(self, prompt: str, timeout: int = 120) -> Optional[str]:
        """Generate response via Claude CLI (fallback)."""
        if not self.claude_path:
            return None

        try:
            result = subprocess.run(
                [
                    self.claude_path,
                    '--print',
                    '--model', self.fallback_model,
                    '--system-prompt', self.SYSTEM_PROMPT,
                    '-'
                ],
                input=prompt,
                capture_output=True, text=True, timeout=timeout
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

    def _generate(self, prompt: str, timeout: int = 120) -> Optional[str]:
        """Generate response - Gemini primary, Claude fallback."""
        # Ethics check
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"

        # Try Gemini first
        response = self._generate_gemini(prompt, timeout)
        if response:
            return response

        # Fallback to Claude
        self.logger.info("GRANDPA_JOE falling back to Claude CLI")
        response = self._generate_claude(prompt, timeout)
        if response:
            return response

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

        # Enrich handicapping queries with context framing
        if context:
            full_prompt = f"Context: {context}\n\nHandicapping Query: {query}"
        else:
            full_prompt = query

        response = await asyncio.to_thread(self._generate, full_prompt)
        source = 'gemini_cli' if self.gemini_path else 'claude_cli'
        return self.create_response(message, {
            'response': response or "GRANDPA_JOE could not generate an analysis.",
            'source': f'grandpa_joe_{source}',
            'model': self.primary_model if self.gemini_path else self.fallback_model
        })

    async def _handle_delegation(self, message: NEXUSMessage) -> NEXUSMessage:
        task = message.payload.get('task', '')
        params = message.payload.get('params', {})
        prompt = f"Handicapping Task: {task}\nParameters: {params}"

        response = await asyncio.to_thread(self._generate, prompt)
        return self.create_response(message, {
            'status': 'completed',
            'task': task,
            'result': response or "Handicapping analysis failed.",
            'source': 'grandpa_joe'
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
