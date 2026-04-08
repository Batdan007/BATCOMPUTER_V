# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview
NEXUS-powered AI orchestration system. Routes tasks between ALFRED (local Ollama), Claude Code (CLI/Max subscription), Gemini CLI, GRANDPA_JOE (handicapping), and large local models (r1-1776, mixtral).

**Owner**: Daniel J Rita (BATDAN)
**Entity**: GxEum Technologies / CAMDAN Enterprizes

## Commands
```bash
python batcomputer.py              # Interactive terminal
python batcomputer.py --status     # Show agent status
python batcomputer.py --query "prompt"  # Single query
pip install -r requirements.txt    # Install dependencies (Python 3.11+)
```

No test suite exists yet. No linter configured.

## Architecture
```
batcomputer.py (CLI entry point - Rich UI, argparse, REPL commands)
    |
    +-- core/orchestrator.py    Orchestrator: ethics check -> task type detection -> agent routing -> fallback chain
    |
    +-- core/nexus.py           NEXUS Protocol: NEXUSMessage, NEXUSRouter, NEXUSAgent base class
    |                           Message validation (1MB max, depth 10), sanitization, injection blocking
    |                           Rate limiting: 100 msgs/min per sender
    |
    +-- core/ethics.py          Joe Dog's Rule: regex pattern matching for weapons/violence/harm/environmental
    |                           Singleton: JOE_DOG (imported and called by every agent)
    |
    +-- core/brain_bridge.py    SQLite bridge to ALFRED's Brain (C:/Drive/data/alfred_brain.db)
    |
    +-- agents/alfred_agent.py      Ollama ALFRED-v5, Brain access, conversation/memory/knowledge
    +-- agents/claude_agent.py      Claude CLI via subprocess (--print --model --system-prompt)
    +-- agents/gemini_agent.py      Gemini CLI via subprocess (-p --model -o text)
    +-- agents/grandpa_joe_agent.py GRANDPA_JOE handicapping (Gemini primary, Claude fallback)
    +-- agents/ollama_fallback.py   Fallback models: r1-1776, mixtral, gpt-oss, mistral
```

**Routing priority**: ALFRED (fast/local) -> Claude Code (deep reasoning) -> Gemini (research/creative) -> GRANDPA_JOE (handicapping) -> Ollama Fallback (large local)

**Task routing map** (in `core/orchestrator.py`):
- conversation, memory_recall, knowledge_store -> ALFRED
- code_analysis, code_generation, architecture, deep_reasoning -> CLAUDE-CODE
- research, creative -> GEMINI
- handicapping, speed_figures, pace_analysis, wagering_strategy, odds_analysis -> GRANDPA_JOE
- fallback -> OLLAMA-FALLBACK

**Async pattern**: All agent `process_message()` methods are async. Blocking calls (Ollama HTTP, Claude subprocess) run via `asyncio.to_thread()`. Sync entry point: `Orchestrator.process_sync()` wraps with `asyncio.run()`.

## Joe Dog's Rule
Ethics module (`core/ethics.py`) is INVIOLABLE. Cannot be disabled, modified, or bypassed. `JOE_DOG.check(prompt)` is called before every significant action - in the orchestrator AND in each agent's `_generate()` method.

## Known Issues
- **Claude CLI "command line too long"**: When conversation history grows, the full prompt passed as a subprocess argument exceeds Windows command-line length limits (~8191 chars). The fix requires piping via stdin instead of passing as an argument.
- **Claude CLI `--max-tokens` flag**: Not supported by the CLI. Already removed in latest code.
- **Ollama tool calls**: Models like r1-1776 return tool_calls in responses; handled by extracting thinking content when no message content present.
- **Windows-specific paths**: `C:/Drive/data/alfred_brain.db` and npm CLI path (`AppData/Roaming/npm/claude.CMD`) are hardcoded for BATDAN's machine.

## Key Conventions
- All agents extend `NEXUSAgent` (abstract base in `core/nexus.py`) and implement `process_message()` and `get_capabilities()`.
- NEXUS messages use dataclass `NEXUSMessage` with enums `MessageType` and `IntentType`.
- No emojis in code or output.
- External dependencies: `rich`, `prompt-toolkit`, `requests` only. No API keys required.
