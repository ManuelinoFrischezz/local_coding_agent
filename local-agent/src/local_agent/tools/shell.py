"""
Shell tools module for executing shell commands.

This module provides a tool for running shell commands in the project workspace,
with timeout and output size limits to ensure safe execution.
"""

import subprocess

from langchain.tools import tool

from local_agent.config import WORKSPACE


# Timeout duration for command execution (seconds)
TIMEOUT = 120

# Maximum characters to include in output (for truncation)
MAX_OUTPUT = 8000


@tool
def run_command(command: str) -> str:
    """
    Execute a shell command in the project workspace.

    Use this tool to run tests, linters, or scripts. Do not use for interactive
    commands or long-running processes like servers. The command is executed with
    a timeout and output is truncated if it exceeds MAX_OUTPUT characters.

    Args:
        command (str): Shell command to execute.

    Returns:
        str: Command execution result including exit code and output.
    """
    try:
        # Execute the shell command in the project workspace with timeout
        result = subprocess.run(
            command,
            shell=True,
            cwd=WORKSPACE,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False
        )
    except subprocess.TimeoutExpired:
        # Return error message if command times out
        return f"Errore: comando interrotto dopo {TIMEOUT} secondi"

    # Combine stdout and stderr, truncate output if too long
    output = result.stdout + result.stderr

    return f"Exit code: {result.returncode}\n{output[-MAX_OUTPUT:]}"
