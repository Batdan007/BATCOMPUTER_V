"""
ALFREDBridge - NEXUS agent connecting to ALFRED_XmYmX

Routes to ALFRED's systems:
- AlfredBrain (full Brain DB with semantic search, patterns, skills)
- CORTEX (5-layer memory with active forgetting)
- Ollama (ALFRED-v5 model for conversation)
- All connected via NEXUS protocol

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
"""

import os
import sys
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

# Path to ALFRED_XmYmX for direct imports
ALFRED_PROJECT_PATH = os.environ.get(
    'ALFRED_PROJECT_PATH',
    os.path.expanduser('~/ALFRED_XmYmX')
)


class _AlfredImporter:
    """Handles isolated imports from ALFRED_XmYmX without breaking BATCOMPUTER_V's core."""

    _entered = False
    _saved_modules = {}

    @classmethod
    def _enter_alfred_context(cls):
        """Swap sys.modules so `from core.X` resolves to ALFRED_XmYmX/core/."""
        if cls._entered or not os.path.isdir(ALFRED_PROJECT_PATH):
            return False
        import importlib.util
        alfred_core = os.path.join(ALFRED_PROJECT_PATH, 'core')

        # Save BATCOMPUTER_V's core modules
        for key in list(sys.modules.keys()):
            if key == 'core' or key.startswith('core.'):
                cls._saved_modules[key] = sys.modules.pop(key)

        if ALFRED_PROJECT_PATH not in sys.path:
            sys.path.insert(0, ALFRED_PROJECT_PATH)

        # Load ALFRED's core package
        core_init = os.path.join(alfred_core, '__init__.py')
        if os.path.isfile(core_init):
            spec = importlib.util.spec_from_file_location(
                'core', core_init, submodule_search_locations=[alfred_core]
            )
            mod = importlib.util.module_from_spec(spec)
            sys.modules['core'] = mod
            spec.loader.exec_module(mod)

        # Pre-load path_manager (needed by brain.py, cortex.py)
        pm_path = os.path.join(alfred_core, 'path_manager.py')
        if os.path.isfile(pm_path):
            pm_spec = importlib.util.spec_from_file_location('core.path_manager', pm_path)
            pm_mod = importlib.util.module_from_spec(pm_spec)
            sys.modules['core.path_manager'] = pm_mod
            pm_spec.loader.exec_module(pm_mod)

        cls._entered = True
        return True

    @classmethod
    def _exit_alfred_context(cls):
        """Restore BATCOMPUTER_V's core modules."""
        if not cls._entered:
            return
        # Remove ALFRED's core modules
        for key in list(sys.modules.keys()):
            if key == 'core' or key.startswith('core.'):
                del sys.modules[key]
        # Restore BATCOMPUTER_V's
        sys.modules.update(cls._saved_modules)
        cls._saved_modules.clear()
        cls._entered = False

    @classmethod
    def load_class(cls, module_path: str, class_name: str):
        """Import a class from ALFRED_XmYmX."""
        import importlib.util
        full_path = os.path.join(ALFRED_PROJECT_PATH, module_path.replace('.', os.sep) + '.py')
        if not os.path.isfile(full_path):
            return None
        spec = importlib.util.spec_from_file_location(f"alfred_xmymx.{module_path}", full_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, class_name, None)


def _load_alfred_systems():
    """Load AlfredBrain and CORTEX from ALFRED_XmYmX in a single context swap."""
    if not os.path.isdir(ALFRED_PROJECT_PATH):
        return None, None

    brain = None
    cortex = None

    try:
        _AlfredImporter._enter_alfred_context()

        # Load AlfredBrain
        try:
            AlfredBrain = _AlfredImporter.load_class('core.brain', 'AlfredBrain')
            if AlfredBrain:
                brain = AlfredBrain()
        except Exception:
            pass

        # Load CORTEX
        try:
            CortexClass = _AlfredImporter.load_class('core.cortex', 'CORTEX')
            if CortexClass:
                cortex = CortexClass()
        except Exception:
            pass

    finally:
        _AlfredImporter._exit_alfred_context()

    return brain, cortex


class ALFREDBridge(NEXUSAgent):
    """
    NEXUS agent bridging BATCOMPUTER_V to ALFRED_XmYmX.

    Integration layers (in priority order):
    1. AlfredBrain  - Full Brain DB (conversations, knowledge, patterns, skills)
    2. CORTEX       - 5-layer memory with active forgetting
    3. BrainBridge  - Lightweight SQLite read for stats/recall
    4. Ollama       - ALFRED-v5 model for conversation generation
    """

    # Preferred ALFRED models in priority order.
    # When ALFRED_V6 is ready, add it to the top of this list.
    PREFERRED_MODELS = [
        "ALFRED_V6",        # Next-gen (in training)
        "llama3.1",         # Fallback
    ]

    def __init__(self, ollama_url: str = "http://localhost:11434",
                 model: str = None, brain_db: Optional[str] = None):
        super().__init__(
            agent_id="ALFRED",
            name="ALFRED Butler AI"
        )
        self.ollama_url = ollama_url.rstrip('/')
        self.model = model  # Will be resolved by _check_ollama
        self.logger = logging.getLogger(__name__)

        # Layer 1+2: Full AlfredBrain + CORTEX from ALFRED_XmYmX
        self.alfred_brain, self.cortex = _load_alfred_systems()
        if self.alfred_brain:
            self.logger.info(f"ALFRED Brain loaded from {ALFRED_PROJECT_PATH}")
        if self.cortex:
            self.logger.info("CORTEX memory system loaded")

        # Layer 3: Lightweight BrainBridge (fallback for stats/recall)
        self.brain = BrainBridge(brain_db)

        # Layer 4: Ollama for conversation generation
        self.available = self._check_ollama()
        self._init_capabilities()

        status = []
        if self.alfred_brain:
            status.append("Brain")
        if self.cortex:
            status.append("CORTEX")
        if self.brain.available:
            status.append("BrainBridge")
        if self.available:
            status.append(f"Ollama({self.model})")

        if status:
            self.logger.info(f"ALFREDBridge ready: {' + '.join(status)}")
            # Available if any subsystem is up
            self.available = True
        else:
            self.logger.warning("ALFREDBridge: no subsystems available")

    def _check_ollama(self) -> bool:
        """Check if Ollama is running with a usable ALFRED model."""
        try:
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            if resp.status_code != 200:
                return False

            models = [m['name'] for m in resp.json().get('models', [])]
            if not models:
                return False

            # If caller specified a model explicitly, try that first
            if self.model:
                for m in models:
                    if self.model in m or m.startswith(self.model):
                        self.model = m
                        return True

            # Walk the preferred list — first available match wins
            for preferred in self.PREFERRED_MODELS:
                for m in models:
                    if preferred in m or m.startswith(preferred):
                        self.model = m
                        self.logger.info(f"Selected ALFRED model: {self.model}")
                        return True

            # Nothing from the preferred list found — use first available
            self.model = models[0]
            self.logger.warning(f"No preferred ALFRED model found, using {self.model}")
            return True
        except Exception:
            return False

    def _generate(self, prompt: str, context: Optional[List[Dict]] = None,
                  max_tokens: int = 2000) -> Optional[str]:
        """Generate response via Ollama."""
        check = JOE_DOG.check(prompt)
        if not check.is_safe:
            return f"Joe Dog's Rule: {check.message}"

        # Try AlfredBrain's generate if available
        if self.alfred_brain and hasattr(self.alfred_brain, 'generate_response'):
            try:
                result = self.alfred_brain.generate_response(prompt)
                if result:
                    return result
            except Exception as e:
                self.logger.debug(f"AlfredBrain generate fallthrough: {e}")

        # Ollama conversation
        try:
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
                    'tools': [],
                },
                timeout=60
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data.get('message', {}).get('content', '')
                if not content:
                    thinking = data.get('message', {}).get('thinking', '')
                    if thinking:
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

    def _recall_memory(self, query: str, limit: int = 5) -> Optional[str]:
        """Recall from best available memory system."""
        # Try AlfredBrain first (has semantic search, TF-IDF)
        if self.alfred_brain:
            try:
                results = self.alfred_brain.recall_knowledge(query, query)
                if results:
                    return results
            except Exception as e:
                self.logger.debug(f"AlfredBrain recall fallthrough: {e}")

        # Try CORTEX next (layered memory with importance/decay)
        if self.cortex:
            try:
                if hasattr(self.cortex, 'recall'):
                    results = self.cortex.recall(query, limit=limit)
                    if results:
                        if isinstance(results, list):
                            return "\n".join(
                                item.content if hasattr(item, 'content') else str(item)
                                for item in results
                            )
                        return str(results)
            except Exception as e:
                self.logger.debug(f"CORTEX recall fallthrough: {e}")

        # Fall back to BrainBridge (lightweight SQLite)
        if self.brain.available:
            return self.brain.recall_knowledge(query)

        return None

    def _store_memory(self, category: str, key: str, value: str) -> bool:
        """Store to best available memory system."""
        stored = False

        # Store in AlfredBrain
        if self.alfred_brain:
            try:
                if hasattr(self.alfred_brain, 'store_knowledge'):
                    self.alfred_brain.store_knowledge(category, key, value)
                    stored = True
            except Exception as e:
                self.logger.debug(f"AlfredBrain store fallthrough: {e}")

        # Store in CORTEX
        if self.cortex:
            try:
                if hasattr(self.cortex, 'store'):
                    self.cortex.store(value, keywords=[category, key])
                    stored = True
            except Exception as e:
                self.logger.debug(f"CORTEX store fallthrough: {e}")

        # Store in BrainBridge
        if self.brain.available:
            result = self.brain.store_knowledge(category, key, value)
            stored = stored or result

        return stored

    def _get_brain_stats(self) -> Dict:
        """Get stats from all available memory systems."""
        stats = {}

        if self.alfred_brain:
            try:
                if hasattr(self.alfred_brain, 'get_stats'):
                    ab_stats = self.alfred_brain.get_stats()
                    stats['alfred_brain'] = ab_stats
            except Exception:
                pass

        if self.cortex:
            try:
                if hasattr(self.cortex, 'get_stats'):
                    stats['cortex'] = self.cortex.get_stats()
            except Exception:
                pass

        if self.brain.available:
            stats['brain_bridge'] = self.brain.get_stats()

        stats['subsystems'] = {
            'alfred_brain': self.alfred_brain is not None,
            'cortex': self.cortex is not None,
            'brain_bridge': self.brain.available,
            'ollama': self._check_ollama(),
        }

        return stats

    def _init_capabilities(self):
        caps = [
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
                description="Recall from Brain + CORTEX + BrainBridge",
                input_schema={'query': 'string', 'limit': 'int?'},
                output_schema={'results': 'array', 'count': 'int'},
                latency_ms=50,
                reliability=0.99
            ),
            AICapability(
                name="knowledge_store",
                description="Store knowledge across all memory systems",
                input_schema={'category': 'string', 'key': 'string', 'value': 'string'},
                output_schema={'success': 'bool'},
                latency_ms=30,
                reliability=0.999
            ),
            AICapability(
                name="brain_stats",
                description="Get stats from all ALFRED subsystems",
                input_schema={},
                output_schema={'stats': 'object'},
                latency_ms=20,
                reliability=0.999
            ),
        ]

        # If AlfredBrain is loaded, expose its extra capabilities
        if self.alfred_brain:
            caps.append(AICapability(
                name="pattern_recognition",
                description="Detect patterns from conversation history",
                input_schema={'query': 'string'},
                output_schema={'patterns': 'array'},
                latency_ms=100,
                reliability=0.90
            ))
            caps.append(AICapability(
                name="semantic_search",
                description="TF-IDF semantic search across Brain knowledge",
                input_schema={'query': 'string', 'limit': 'int?'},
                output_schema={'results': 'array'},
                latency_ms=200,
                reliability=0.92
            ))

        self.capabilities = caps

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

        # Memory recall
        if capability == 'memory_recall' or 'remember' in query.lower():
            results = await asyncio.to_thread(self._recall_memory, query)
            return self.create_response(message, {
                'response': results or "No matching memory found, sir.",
                'source': 'nexus_memory',
            })

        # Brain stats
        if capability == 'brain_stats':
            stats = await asyncio.to_thread(self._get_brain_stats)
            return self.create_response(message, {
                'response': stats,
                'source': 'brain_stats'
            })

        # Semantic search (if AlfredBrain available)
        if capability == 'semantic_search' and self.alfred_brain:
            results = await asyncio.to_thread(self._recall_memory, query)
            return self.create_response(message, {
                'response': results or "No semantic matches found.",
                'source': 'alfred_brain_semantic',
            })

        # Pattern recognition
        if capability == 'pattern_recognition' and self.alfred_brain:
            try:
                if hasattr(self.alfred_brain, 'get_patterns'):
                    patterns = await asyncio.to_thread(self.alfred_brain.get_patterns, query)
                    return self.create_response(message, {
                        'response': patterns,
                        'source': 'alfred_brain_patterns',
                    })
            except Exception:
                pass

        # Conversation - enrich prompt with memory context, then generate
        context_data = message.payload.get('context', {})
        conversation_history = context_data.get('history', [])

        # Pull relevant memory to augment the prompt
        memory_context = await asyncio.to_thread(self._recall_memory, query, 3)

        enriched_prompt = query
        if memory_context and len(str(memory_context)) > 10:
            enriched_prompt = (
                f"Relevant memory context:\n{memory_context}\n\n"
                f"User query: {query}"
            )

        response = await asyncio.to_thread(
            self._generate, enriched_prompt, conversation_history
        )

        # Store the conversation in memory systems
        if response:
            asyncio.get_event_loop().call_soon(
                lambda: asyncio.ensure_future(
                    asyncio.to_thread(
                        self._store_memory, 'conversation', query[:100], response[:500]
                    )
                )
            )

        return self.create_response(message, {
            'response': response or "ALFRED is unavailable, sir.",
            'source': 'nexus_conversation',
            'model': self.model,
            'memory_augmented': memory_context is not None,
        })

    async def _handle_delegation(self, message: NEXUSMessage) -> NEXUSMessage:
        task = message.payload.get('task', '')
        params = message.payload.get('params', {})

        if task == 'store_knowledge':
            success = await asyncio.to_thread(
                self._store_memory,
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
