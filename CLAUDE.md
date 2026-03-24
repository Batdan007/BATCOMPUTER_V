# BATCOMPUTER_V

## Overview
NEXUS-powered AI orchestration system. Routes tasks between ALFRED (local Ollama), Claude Code (CLI/Max subscription), and large local models (r1-1776, mixtral).

**Owner**: Daniel J Rita (BATDAN)
**Entity**: GxEum Technologies / CAMDAN Enterprizes

## Commands
```bash
python batcomputer.py              # Interactive terminal
python batcomputer.py --status     # Show agent status
python batcomputer.py --query "prompt"  # Single query
```

## Architecture
```
BATCOMPUTER_V (Orchestrator)
    |
    +-- NEXUS Router (message routing, validation, sanitization)
    |
    +-- ALFRED Agent (Ollama ALFRED-v5, Brain database)
    |       |-- conversation, memory_recall, knowledge_store
    |       |-- Connects to: C:/Drive/data/alfred_brain.db
    |
    +-- Claude Code Agent (CLI --print, Max subscription)
    |       |-- deep_reasoning, code_analysis, code_generation, architecture
    |       |-- No API key needed
    |
    +-- Ollama Fallback (r1-1776, mixtral, gpt-oss)
            |-- deep_reasoning, conversation
            |-- For when Claude CLI unavailable

Priority: ALFRED (fast) -> Claude Code (deep) -> Ollama Fallback (large)
No consensus. Smart routing by task type.
```

## Joe Dog's Rule
Ethics module is INVIOLABLE. Cannot be disabled, modified, or bypassed.
Checked before every significant action.
