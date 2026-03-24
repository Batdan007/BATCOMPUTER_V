"""
BATCOMPUTER_V Orchestrator - Priority-based agent routing

Simple priority fallback. No consensus. Pick the best agent for the task.

Priority Chain:
1. ALFRED (local, fast, memory, conversation)
2. Claude Code CLI (deep reasoning, code, architecture - Max subscription)
3. Ollama Fallback (r1-1776, mixtral - large local models)

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
"""

import os
import logging
import asyncio
from typing import Dict, List, Optional, Any, Callable

from core.nexus import NEXUSRouter, NEXUSMessage, MessageType, IntentType
from core.ethics import JOE_DOG
from core.brain_bridge import BrainBridge
from agents.alfred_agent import ALFREDBridge
from agents.claude_agent import ClaudeCodeAgent
from agents.ollama_fallback import OllamaFallbackAgent


# Task types and which agent handles them best
TASK_ROUTING = {
    # ALFRED handles: conversation, memory, quick answers
    'conversation': 'ALFRED',
    'memory_recall': 'ALFRED',
    'knowledge_store': 'ALFRED',
    'brain_stats': 'ALFRED',
    'quick_answer': 'ALFRED',

    # Claude handles: code, architecture, deep reasoning
    'code_analysis': 'CLAUDE-CODE',
    'code_generation': 'CLAUDE-CODE',
    'architecture': 'CLAUDE-CODE',
    'deep_reasoning': 'CLAUDE-CODE',
    'refactor': 'CLAUDE-CODE',
    'debug': 'CLAUDE-CODE',
    'explain': 'CLAUDE-CODE',

    # Fallback handles: when others fail
    'fallback': 'OLLAMA-FALLBACK',
}

# Keywords that suggest routing to Claude
CLAUDE_KEYWORDS = [
    'code', 'function', 'class', 'bug', 'fix', 'refactor', 'implement',
    'architecture', 'design', 'system', 'database', 'api', 'deploy',
    'python', 'javascript', 'typescript', 'react', 'next.js', 'fastapi',
    'analyze', 'review', 'optimize', 'build', 'create module',
    'git', 'commit', 'pull request', 'repository',
]

# Keywords that suggest routing to ALFRED
ALFRED_KEYWORDS = [
    'remember', 'recall', 'memory', 'knowledge', 'brain',
    'how are you', 'hello', 'good morning', 'good evening',
    'weather', 'time', 'date', 'news', 'search',
    'tell me', 'what do you think', 'opinion',
]


class Orchestrator:
    """
    BATCOMPUTER_V Orchestrator.

    Routes tasks to the best agent. No consensus - just smart routing.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.router = NEXUSRouter()
        self.brain = None
        self.agents = {}
        self.conversation_history: List[Dict] = []

        self._init_agents()

    def _init_agents(self):
        """Initialize and register all agents. Reads config from env vars."""
        # ALFRED - local butler
        self.alfred = ALFREDBridge(
            ollama_url=os.environ.get('ALFRED_OLLAMA_URL', 'http://localhost:11434'),
            model=os.environ.get('ALFRED_MODEL', 'ALFRED-v5'),
            brain_db=os.environ.get('ALFRED_BRAIN_DB'),
        )
        self.router.register_agent(self.alfred)
        self.agents['ALFRED'] = self.alfred
        self.brain = self.alfred.brain

        # Claude Code - deep reasoning via CLI
        self.claude = ClaudeCodeAgent(
            model=os.environ.get('CLAUDE_MODEL', 'claude-sonnet-4-5-20250929'),
        )
        self.router.register_agent(self.claude)
        self.agents['CLAUDE-CODE'] = self.claude

        # Ollama Fallback - large local models
        self.fallback = OllamaFallbackAgent(
            ollama_url=os.environ.get('FALLBACK_OLLAMA_URL', 'http://localhost:11434'),
        )
        self.router.register_agent(self.fallback)
        self.agents['OLLAMA-FALLBACK'] = self.fallback

    def get_status(self) -> Dict[str, Any]:
        """Get status of all agents."""
        status = {}
        for name, agent in self.agents.items():
            status[name] = {
                'available': agent.available,
                'capabilities': [c.name for c in agent.get_capabilities()],
            }
            if hasattr(agent, 'model'):
                status[name]['model'] = agent.model
        if self.brain:
            status['brain'] = {
                'available': self.brain.available,
                'stats': self.brain.get_stats() if self.brain.available else {}
            }
        return status

    def _detect_task_type(self, prompt: str) -> str:
        """Detect what type of task this is to route to the right agent."""
        prompt_lower = prompt.lower()

        # Check for explicit routing hints
        if prompt_lower.startswith('/alfred '):
            return 'conversation'
        if prompt_lower.startswith('/claude '):
            return 'deep_reasoning'
        if prompt_lower.startswith('/code '):
            return 'code_generation'

        # Memory operations
        if any(kw in prompt_lower for kw in ['remember', 'recall', 'what do you know about']):
            return 'memory_recall'

        # Code-related
        for kw in CLAUDE_KEYWORDS:
            if kw in prompt_lower:
                return 'code_analysis'

        # Default to conversation (ALFRED)
        return 'conversation'

    def _get_target_agent(self, task_type: str) -> str:
        """Get the target agent ID for a task type."""
        agent_id = TASK_ROUTING.get(task_type, 'ALFRED')

        # Check if target agent is available, fallback if not
        agent = self.agents.get(agent_id)
        if agent and agent.available:
            return agent_id

        # Fallback chain
        if agent_id == 'CLAUDE-CODE':
            if self.fallback.available:
                return 'OLLAMA-FALLBACK'
            if self.alfred.available:
                return 'ALFRED'
        elif agent_id == 'ALFRED':
            if self.claude.available:
                return 'CLAUDE-CODE'
            if self.fallback.available:
                return 'OLLAMA-FALLBACK'

        # Last resort: anything available
        for name, a in self.agents.items():
            if a.available:
                return name
        return 'ALFRED'  # Even if unavailable, try

    async def process(self, prompt: str, on_status: Optional[Callable[[str], None]] = None) -> str:
        """
        Process a user prompt. Routes to best agent automatically.

        Args:
            prompt: User's input text
            on_status: Optional callback to report status updates for UI display

        Returns the response text.
        """
        def _status(msg: str):
            if on_status:
                on_status(msg)

        # Ethics check first - always
        _status("Checking Joe Dog's Rule...")
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.suggestion}"

        # Detect task type and route
        _status("Detecting task type...")
        task_type = self._detect_task_type(prompt)
        target_id = self._get_target_agent(task_type)

        _status(f"Routing [{task_type}] -> {target_id}")
        self.logger.info(f"Routing [{task_type}] -> {target_id}")

        # Strip routing prefixes
        clean_prompt = prompt
        for prefix in ['/alfred ', '/claude ', '/code ']:
            if clean_prompt.lower().startswith(prefix):
                clean_prompt = clean_prompt[len(prefix):]

        # Build NEXUS message
        msg = NEXUSMessage(
            id=f"MSG-BAT-{__import__('uuid').uuid4().hex[:8]}",
            message_type=MessageType.QUERY,
            intent=IntentType.INFORMATION_REQUEST,
            sender_id="BATCOMPUTER_V",
            receiver_id=target_id,
            payload={
                'query': clean_prompt,
                'context': {
                    'history': self.conversation_history[-5:],
                    'task_type': task_type,
                }
            },
            priority=7
        )

        # Route through NEXUS
        _status(f"Processing via {target_id}...")
        response = await self.router.route_message(msg)

        if response and response.message_type != MessageType.ERROR:
            result = response.payload.get('response', {})
            if isinstance(result, dict):
                text = result.get('response', str(result))
            else:
                text = str(result)

            source = response.payload.get('response', {})
            if isinstance(source, dict):
                agent_source = source.get('source', target_id)
            else:
                agent_source = target_id

            # Store in conversation history
            self.conversation_history.append({
                'user_message': prompt,
                'ai_response': text,
                'agent': agent_source,
                'task_type': task_type,
            })

            return text
        elif response:
            error = response.payload.get('error', 'Unknown error')
            return f"Error: {error}"
        else:
            return "All agents failed to respond."

    def process_sync(self, prompt: str, on_status: Optional[Callable[[str], None]] = None) -> str:
        """Synchronous wrapper for process()."""
        return asyncio.run(self.process(prompt, on_status=on_status))
