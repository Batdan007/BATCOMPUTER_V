"""
BATCOMPUTER_V Orchestrator - Priority-based agent routing

Simple priority fallback. No consensus. Pick the best agent for the task.

Priority Chain:
1. ALFRED (local, fast, memory, conversation)
2. Claude Code CLI (deep reasoning, code, architecture - Max subscription)
3. Gemini CLI (research, analysis, creative)
4. GRANDPA_JOE (handicapping - Gemini primary, Claude fallback)
5. Ollama Fallback (r1-1776, mixtral - large local models)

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
from agents.gemini_agent import GeminiAgent
from agents.grandpa_joe_agent import GrandpaJoeAgent
from agents.ollama_fallback import OllamaFallbackAgent
from agents.redhood_agent import RedHoodAgent
from agents.redrobin_agent import RedRobinAgent
from agents.waynerobin_agent import WayneRobinAgent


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

    # Gemini handles: research, analysis, creative
    'research': 'GEMINI',
    'creative': 'GEMINI',

    # RED HOOD handles: offensive security, pentesting
    'pentesting': 'RED-HOOD',
    'vulnerability': 'RED-HOOD',
    'exploit': 'RED-HOOD',
    'red_team': 'RED-HOOD',
    'security_scan': 'RED-HOOD',

    # RED ROBIN handles: OSINT, intelligence, recon
    'osint': 'RED-ROBIN',
    'intelligence': 'RED-ROBIN',
    'recon': 'RED-ROBIN',
    'threat_intel': 'RED-ROBIN',
    'investigate': 'RED-ROBIN',

    # WAYNE ROBIN handles: DevOps, infra, deployment
    'devops': 'WAYNE-ROBIN',
    'deploy': 'WAYNE-ROBIN',
    'infrastructure': 'WAYNE-ROBIN',
    'monitoring': 'WAYNE-ROBIN',
    'automation': 'WAYNE-ROBIN',
    'ci_cd': 'WAYNE-ROBIN',

    # GRANDPA_JOE handles: all handicapping
    'handicapping': 'GRANDPA_JOE',
    'speed_figures': 'GRANDPA_JOE',
    'pace_analysis': 'GRANDPA_JOE',
    'wagering_strategy': 'GRANDPA_JOE',
    'odds_analysis': 'GRANDPA_JOE',
    'trainer_jockey': 'GRANDPA_JOE',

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

# Keywords that suggest routing to Gemini
GEMINI_KEYWORDS = [
    'research', 'look up', 'find out', 'summarize', 'compare',
    'creative', 'write', 'brainstorm', 'ideate', 'draft',
]

# Keywords that suggest routing to RED HOOD (Jason)
REDHOOD_KEYWORDS = [
    'pentest', 'penetration test', 'vulnerability', 'vuln', 'exploit',
    'red team', 'offensive', 'attack surface', 'injection', 'xss',
    'sqli', 'rce', 'ssrf', 'idor', 'payload', 'shell', 'reverse shell',
    'privilege escalation', 'lateral movement', 'c2', 'command and control',
    'brute force', 'crack', 'hash', 'buffer overflow', 'fuzzing',
    'malware', 'ransomware', 'phishing', 'social engineering',
    'red hood', 'jason', 'redhood',
]

# Keywords that suggest routing to RED ROBIN (Tim)
REDROBIN_KEYWORDS = [
    'osint', 'intelligence', 'investigate', 'recon', 'reconnaissance',
    'whois', 'dns lookup', 'subdomain', 'digital footprint', 'dossier',
    'threat intel', 'ioc', 'indicator', 'ttp', 'threat actor',
    'background check', 'public records', 'corporate filing', 'sec filing',
    'certificate transparency', 'shodan', 'censys', 'domain intel',
    'link analysis', 'pattern', 'correlation', 'timeline',
    'red robin', 'tim', 'redrobin',
]

# Keywords that suggest routing to WAYNE ROBIN (Damian)
WAYNEROBIN_KEYWORDS = [
    'deploy', 'deployment', 'devops', 'ci/cd', 'pipeline', 'github actions',
    'docker', 'kubernetes', 'k8s', 'container', 'terraform', 'ansible',
    'infrastructure', 'server', 'cloud', 'aws', 'gcp', 'azure',
    'vercel', 'render', 'cloudflare', 'nginx', 'ssl', 'certificate',
    'monitoring', 'grafana', 'prometheus', 'uptime', 'health check',
    'backup', 'restore', 'cron', 'scheduled', 'automate', 'automation',
    'scale', 'load balancer', 'cdn', 'dns', 'firewall',
    'wayne robin', 'damian', 'waynerobin',
]

# Keywords that suggest routing to GRANDPA_JOE
HANDICAPPING_KEYWORDS = [
    'handicap', 'horse', 'race', 'racing', 'track', 'derby', 'stakes',
    'speed figure', 'beyer', 'bris', 'timeform', 'pace', 'trip',
    'jockey', 'trainer', 'post position', 'morning line', 'odds',
    'exacta', 'trifecta', 'superfecta', 'pick 3', 'pick 4', 'pick 5', 'pick 6',
    'daily double', 'wager', 'bet', 'overlay', 'underlay',
    'furlong', 'turf', 'dirt', 'synthetic', 'maiden', 'claiming',
    'allowance', 'graded stakes', 'breeder', 'pedigree', 'sire', 'dam',
    'workout', 'bullet', 'class drop', 'class rise', 'form cycle',
    'grandpa joe', 'grandpa_joe',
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

        # Gemini - research, analysis, creative via CLI
        self.gemini = GeminiAgent()
        self.router.register_agent(self.gemini)
        self.agents['GEMINI'] = self.gemini

        # GRANDPA_JOE - handicapping (Gemini primary, Claude fallback)
        self.grandpa_joe = GrandpaJoeAgent()
        self.router.register_agent(self.grandpa_joe)
        self.agents['GRANDPA_JOE'] = self.grandpa_joe

        # RED HOOD (Jason) - offensive security
        self.redhood = RedHoodAgent(
            ollama_url=os.environ.get('REDHOOD_OLLAMA_URL', 'http://localhost:11434'),
            model=os.environ.get('REDHOOD_MODEL', 'ALFRED_V6:latest'),
        )
        self.router.register_agent(self.redhood)
        self.agents['RED-HOOD'] = self.redhood

        # RED ROBIN (Tim) - OSINT and intelligence
        self.redrobin = RedRobinAgent(
            ollama_url=os.environ.get('REDROBIN_OLLAMA_URL', 'http://localhost:11434'),
            model=os.environ.get('REDROBIN_MODEL', 'ALFRED_V6:latest'),
        )
        self.router.register_agent(self.redrobin)
        self.agents['RED-ROBIN'] = self.redrobin

        # WAYNE ROBIN (Damian) - autonomous ops
        self.waynerobin = WayneRobinAgent(
            ollama_url=os.environ.get('WAYNEROBIN_OLLAMA_URL', 'http://localhost:11434'),
            model=os.environ.get('WAYNEROBIN_MODEL', 'ALFRED_V6:latest'),
        )
        self.router.register_agent(self.waynerobin)
        self.agents['WAYNE-ROBIN'] = self.waynerobin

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
        if prompt_lower.startswith('/gemini '):
            return 'research'
        if prompt_lower.startswith('/grandpajoe ') or prompt_lower.startswith('/handicap '):
            return 'handicapping'
        if prompt_lower.startswith('/redhood ') or prompt_lower.startswith('/jason '):
            return 'pentesting'
        if prompt_lower.startswith('/redrobin ') or prompt_lower.startswith('/tim '):
            return 'osint'
        if prompt_lower.startswith('/waynerobin ') or prompt_lower.startswith('/damian '):
            return 'devops'

        # Handicapping - check first (most specific)
        for kw in HANDICAPPING_KEYWORDS:
            if kw in prompt_lower:
                return 'handicapping'

        # Memory operations
        if any(kw in prompt_lower for kw in ['remember', 'recall', 'what do you know about']):
            return 'memory_recall'

        # RED HOOD - offensive security
        for kw in REDHOOD_KEYWORDS:
            if kw in prompt_lower:
                return 'pentesting'

        # RED ROBIN - OSINT/intelligence
        for kw in REDROBIN_KEYWORDS:
            if kw in prompt_lower:
                return 'osint'

        # WAYNE ROBIN - DevOps/infra
        for kw in WAYNEROBIN_KEYWORDS:
            if kw in prompt_lower:
                return 'devops'

        # Code-related
        for kw in CLAUDE_KEYWORDS:
            if kw in prompt_lower:
                return 'code_analysis'

        # Gemini research/creative
        for kw in GEMINI_KEYWORDS:
            if kw in prompt_lower:
                return 'research'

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
            if self.gemini.available:
                return 'GEMINI'
            if self.fallback.available:
                return 'OLLAMA-FALLBACK'
            if self.alfred.available:
                return 'ALFRED'
        elif agent_id == 'GEMINI':
            if self.claude.available:
                return 'CLAUDE-CODE'
            if self.fallback.available:
                return 'OLLAMA-FALLBACK'
        elif agent_id == 'GRANDPA_JOE':
            if self.gemini.available:
                return 'GEMINI'
            if self.claude.available:
                return 'CLAUDE-CODE'
        elif agent_id == 'ALFRED':
            if self.claude.available:
                return 'CLAUDE-CODE'
            if self.gemini.available:
                return 'GEMINI'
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
        for prefix in ['/alfred ', '/claude ', '/code ', '/gemini ', '/grandpajoe ', '/handicap ']:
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
