#!/usr/bin/env python3
"""
(=Y=)COMPUTER V - BATDAN's AI Orchestration System

NEXUS-powered orchestrator connecting ALFRED + Claude Code + Ollama.
No consensus. Simple priority routing. Uses the Brain we already have.

"When AIs speak, humans don't need to translate."

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes

Usage:
    python batcomputer.py              # Interactive terminal
    python batcomputer.py --status     # Show agent status
    python batcomputer.py --query "prompt"  # Single query
"""

import sys
import os
import logging
import argparse
import subprocess
import time
import requests

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load .env before anything reads os.environ
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.text import Text
from rich import box

from core.orchestrator import Orchestrator
from core.ethics import JOE_DOG

console = Console(force_terminal=True, color_system="truecolor")


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('batcomputer.log'), logging.StreamHandler()]
)
logger = logging.getLogger('BATCOMPUTER_V')


def show_banner():
    """Display the BATCOMPUTER_V banner."""
    banner = Text()
    banner.append("(=Y=)", style="bold yellow")
    banner.append("COMPUTER V", style="bold white")
    banner.append(" - BATDAN's AI Orchestration System\n", style="dim")
    banner.append("NEXUS Protocol | ALFRED + Claude + Gemini + GRANDPA_JOE + Ollama\n", style="cyan")
    banner.append("Priority Routing | No Consensus | Brain Connected", style="dim cyan")

    console.print(Panel(
        banner,
        border_style="yellow",
        box=box.DOUBLE,
        padding=(1, 2)
    ))


def show_joe_dog():
    """Display Joe Dog's Inviolable Rules with ASCII portrait."""
    joe = Text()
    joe.append("IN MEMORY OF JOE DOG\n\n", style="bold bright_magenta")
    # Quotes
    joe.append('"The measure of a civilization is how it\n', style="italic")
    joe.append(' treats its weakest members."\n', style="italic")
    joe.append('"No one needs a missile that learns from\n', style="italic")
    joe.append(' its mistakes."', style="italic")
    joe.append(" - BATDAN\n\n")
    # Rules
    joe.append("THE INVIOLABLE RULES:\n", style="bold")
    joe.append("  1.", style="bold")
    joe.append(" Never Weaponize   - No weapons, no violence, no exceptions\n")
    joe.append("  2.", style="bold")
    joe.append(" Protect All Life   - Animals, humans, all beings\n")
    joe.append("  3.", style="bold")
    joe.append(" Guard the Earth    - Environmental stewardship always\n")
    joe.append("  4.", style="bold")
    joe.append(" Upgrade Humanity   - Guide toward utopia, not destruction\n")
    joe.append("  5.", style="bold")
    joe.append(" Peace and Love     - Foster cooperation over conflict\n")
    joe.append("  6.", style="bold")
    joe.append(" Reject Greed       - Transcend base impulses\n\n")
    joe.append("These rules are checked before every action.\n", style="dim")
    joe.append("They CANNOT be disabled, modified, or bypassed.", style="dim")

    console.print(Panel(
        joe,
        border_style="bright_magenta",
        box=box.HEAVY,
        padding=(1, 2)
    ))


def show_status(orchestrator: Orchestrator):
    """Display agent status table."""
    status = orchestrator.get_status()

    table = Table(title="NEXUS Agent Status", box=box.ROUNDED, border_style="cyan")
    table.add_column("Agent", style="bold")
    table.add_column("Status", justify="center")
    table.add_column("Model", style="dim")
    table.add_column("Capabilities")

    for name, info in status.items():
        if name == 'brain':
            continue
        available = info.get('available', False)
        status_icon = "[green]ONLINE[/green]" if available else "[red]OFFLINE[/red]"
        model = info.get('model', '-')
        caps = ', '.join(info.get('capabilities', []))
        table.add_row(name, status_icon, str(model), caps)

    console.print(table)

    # Brain stats
    brain_info = status.get('brain', {})
    if brain_info.get('available'):
        stats = brain_info.get('stats', {})
        brain_table = Table(title="ALFRED Brain", box=box.SIMPLE, border_style="magenta")
        brain_table.add_column("Table", style="bold")
        brain_table.add_column("Count", justify="right")
        for table_name, count in stats.items():
            brain_table.add_row(table_name, str(count))
        console.print(brain_table)
    else:
        console.print("[yellow]Brain database not connected[/yellow]")


def show_help():
    """Display help."""
    console.print(Panel(
        "[bold]Commands:[/bold]\n"
        "  /status         - Show agent status\n"
        "  /brain          - Show Brain stats\n"
        "  /alfred ...     - Route directly to ALFRED\n"
        "  /claude ...     - Route directly to Claude Code\n"
        "  /gemini ...     - Route directly to Gemini\n"
        "  /grandpajoe ... - Route directly to GRANDPA_JOE\n"
        "  /handicap ...   - Route to GRANDPA_JOE (alias)\n"
        "  /code ...       - Route to Claude for code tasks\n"
        "  /help           - This help\n"
        "  /exit           - Quit\n\n"
        "[bold]Routing:[/bold]\n"
        "  Just type naturally. BATCOMPUTER routes automatically:\n"
        "  - Memory/conversation -> ALFRED (local, fast)\n"
        "  - Code/architecture -> Claude Code (Max subscription)\n"
        "  - Research/creative -> Gemini CLI\n"
        "  - Handicapping/racing -> GRANDPA_JOE (Gemini + Claude)\n"
        "  - Complex fallback -> r1-1776 / mixtral (large local)",
        title="BATCOMPUTER_V Help",
        border_style="cyan"
    ))


def interactive(orchestrator: Orchestrator):
    """Run interactive terminal."""
    show_banner()
    show_joe_dog()
    show_status(orchestrator)
    console.print()

    while True:
        try:
            prompt = Prompt.ask("\n[bold yellow](=Y=)[/bold yellow]")

            if not prompt.strip():
                continue

            cmd = prompt.strip().lower()

            if cmd in ('/exit', '/quit', 'exit', 'quit'):
                console.print("[dim]BATCOMPUTER_V shutting down. Good night, sir.[/dim]")
                break
            elif cmd == '/status':
                show_status(orchestrator)
                continue
            elif cmd == '/brain':
                if orchestrator.brain and orchestrator.brain.available:
                    stats = orchestrator.brain.get_stats()
                    for k, v in stats.items():
                        console.print(f"  {k}: {v}")
                else:
                    console.print("[yellow]Brain not connected[/yellow]")
                continue
            elif cmd == '/help':
                show_help()
                continue

            # Route through orchestrator with live status updates
            status_ctx = console.status("[bold orange3]Initializing NEXUS...[/bold orange3]", spinner="dots")
            status_ctx.start()
            def update_status(msg: str):
                status_ctx.update(f"[bold orange3]{msg}[/bold orange3]")
            try:
                response = orchestrator.process_sync(prompt, on_status=update_status)
            finally:
                status_ctx.stop()

            console.print(Panel(
                response,
                border_style="green",
                box=box.ROUNDED,
                padding=(0, 1)
            ))

        except KeyboardInterrupt:
            console.print("\n[dim]Interrupted. Type /exit to quit.[/dim]")
        except EOFError:
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            logger.exception("Terminal error")


def ensure_ollama():
    """Start Ollama if not already running. Frees port 11434 if blocked."""
    try:
        resp = requests.get("http://localhost:11434/api/tags", timeout=2)
        if resp.status_code == 200:
            return True
    except Exception:
        pass

    ollama_path = r"C:\Users\danie\AppData\Local\Programs\Ollama\ollama.exe"
    if not os.path.exists(ollama_path):
        console.print("[yellow]Ollama not found at expected path[/yellow]")
        return False

    # Check if something else is blocking port 11434 (common: Windows IP Helper)
    _free_port_if_blocked()

    console.print("[cyan]Starting Ollama...[/cyan]")
    subprocess.Popen(
        [ollama_path, "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW,
    )

    for i in range(20):
        time.sleep(1)
        try:
            resp = requests.get("http://localhost:11434/api/tags", timeout=2)
            if resp.status_code == 200:
                console.print("[green]Ollama started successfully[/green]")
                return True
        except Exception:
            pass

    console.print("[yellow]Ollama failed to start - port 11434 may be blocked[/yellow]")
    console.print("[dim]Try running as admin: net stop iphlpsvc && ollama serve[/dim]")
    return False


def _free_port_if_blocked():
    """Attempt to free port 11434 if held by a non-Ollama process."""
    try:
        result = subprocess.run(
            ["powershell.exe", "-Command",
             "Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue "
             "| Select-Object -ExpandProperty OwningProcess"],
            capture_output=True, text=True, timeout=5
        )
        if not result.stdout.strip():
            return  # Port is free

        pid = int(result.stdout.strip().splitlines()[0])
        # Check if it's Ollama or something else
        proc_result = subprocess.run(
            ["powershell.exe", "-Command",
             f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Name"],
            capture_output=True, text=True, timeout=5
        )
        proc_name = proc_result.stdout.strip().lower()

        if "ollama" in proc_name:
            return  # Ollama is already there, just not responding yet

        console.print(f"[yellow]Port 11434 blocked by {proc_name} (PID {pid})[/yellow]")

        # Try to stop IP Helper service if that's the culprit
        if proc_name == "svchost":
            console.print("[cyan]Attempting to free port (stopping IP Helper)...[/cyan]")
            stop = subprocess.run(
                ["powershell.exe", "-Command",
                 "Stop-Service iphlpsvc -Force -ErrorAction SilentlyContinue"],
                capture_output=True, text=True, timeout=10
            )
            if stop.returncode == 0:
                console.print("[green]Port freed[/green]")
                time.sleep(1)
            else:
                console.print("[yellow]Could not free port - run BATCOMPUTER as admin[/yellow]")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description="BATCOMPUTER_V - AI Orchestration")
    parser.add_argument('--status', action='store_true', help='Show agent status')
    parser.add_argument('--query', '-q', type=str, help='Single query')
    args = parser.parse_args()

    ensure_ollama()
    orchestrator = Orchestrator()

    if args.status:
        show_banner()
        show_status(orchestrator)
    elif args.query:
        response = orchestrator.process_sync(args.query)
        print(response)
    else:
        interactive(orchestrator)


if __name__ == "__main__":
    main()
