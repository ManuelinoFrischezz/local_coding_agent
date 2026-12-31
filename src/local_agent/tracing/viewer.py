"""
Viewer for browsing and displaying local agent traces.

Provides interactive commands to list saved trace files and view their contents.
"""

import json
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from local_agent.tracing.tracing import TRACE_DIR

console = Console()


def read(path):
    """
    Read and parse a JSONL trace file.

    Reads the file content, splits into lines, and parses each line as JSON.

    Args:
        path: Path to the JSONL file.

    Returns:
        List of parsed records from the file.
    """
    # Read file content and split into lines
    lines = path.read_text(encoding="utf-8").splitlines()
    # Parse each line as JSON record
    return [json.loads(line) for line in lines]


def browse(limit: int, full: bool) -> None:
    """
    List saved trace files and allow selection.

    Sorts files chronologically (by timestamp), shows summary table with
    metadata, and lets user select a file to view in detail.

    Args:
        limit: Maximum number of files to show in the list.
        full: Flag not used here but passed through to show() function.
    """
    # Files are named by timestamp, so alphabetical order is chronological
    files = sorted(TRACE_DIR.glob("*.jsonl"), reverse=True)[:limit]
    if not files:
        console.print("No traces saved.")
        return

    # Create table with column headers
    table = Table("N.", "Data", "Modello", "Thread", "Richiesta")
    # Iterate through files and add rows with extracted metadata
    for i, path in enumerate(files, 1):
        first = read(path)[0]
        table.add_row(str(i), first["time"][:19].replace("T", " "),
                      first.get("model", "-"),
                      first.get("thread_id", "-")[:8],
                      Text(first["text"][:80]))
    # Print the summary table to console
    console.print(table)

    # Get user's selection from input
    choice = console.input("Numero (Invio per uscire): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(files):
        # Show selected file in detail mode
        show(read(files[int(choice) - 1]), full)


def show(records, full: bool) -> None:
    """
    Display trace records in detailed format.

    Groups events by run_id and shows them chronologically with relevant
    metadata like timing, tokens, and tool calls.

    Args:
        records: List of parsed trace records.
        full: If True, show full content; otherwise truncate long bodies.
    """
    # Define helper function to create styled panels
    def panel(title, body, color):
        # Convert body to string and truncate if not in full mode
        body = str(body)
        if not full and len(body) > 1000:
            body = body[:1000] + "\n[...] usa --full per vedere tutto"
        # Print formatted panel with title and color styling
        console.print(Panel(Text(body), title=Text(title), border_style=color))

    # Build dictionary of end/error events by run_id for quick lookup
    ends = {r["run_id"]: r for r in records
            if r["event"].endswith(("_end", "_error"))}

    # Process each record chronologically
    for r in records:
        event = r["event"]
        if event == "request":
            # Display initial request with model, thread, and content
            panel("Richiesta",
                  f"Modello: {r.get('model', '-')}\n"
                  f"Thread: {r.get('thread_id', '-')}\n\n{r['text']}",
                  "cyan")
        elif event == "approval":
            # Display approval decision for a tool call
            panel(f"Approvazione: {r['name']}", r["decision"], "yellow")
        elif event in ("llm_start", "tool_start"):
            # Get end event to calculate timing and extract results
            end = ends.get(r["run_id"], {})
            seconds = "?"
            if end:
                delta = (datetime.fromisoformat(end["time"])
                         - datetime.fromisoformat(r["time"]))
                seconds = f"{delta.total_seconds():.1f}"

            if event == "tool_start":
                # Display tool call with input/output or error
                result = end.get("error") or end.get("output", "")
                panel(f"Tool: {r['name']} ({seconds}s)",
                      f"Input: {r['input']}\n\nOutput: {result}",
                      "red" if "error" in end else "green")
                continue

            # Build parts list for LLM events
            parts = []
            if end.get("thinking"):
                parts.append(f"Thinking:\n{end['thinking']}")
            if end.get("text"):
                parts.append(f"Risposta:\n{end['text']}")
            for call in end.get("tool_calls") or []:
                parts.append(f"Chiede: {call['name']} {call['args']}")
            if end.get("error"):
                parts.append(f"Errore: {end['error']}")
            tokens = end.get("tokens") or {}
            # Display LLM event with timing and token usage
            panel(f"Modello ({seconds}s, token in "
                  f"{tokens.get('input_tokens', '?')} / out "
                  f"{tokens.get('output_tokens', '?')})",
                  "\n\n".join(parts), "magenta")
