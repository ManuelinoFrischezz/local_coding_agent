import subprocess

from langchain.tools import tool

from local_agent.config import WORKSPACE

TIMEOUT = 120
MAX_OUTPUT = 8000


@tool
def run_command(command: str) -> str:
    """Esegue un comando shell nella cartella del progetto.
    Usalo per lanciare test, linter o script. Non usarlo per comandi
    interattivi o che restano in esecuzione, come un server."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=WORKSPACE,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return f"Errore: comando interrotto dopo {TIMEOUT} secondi"

    output = result.stdout + result.stderr
    return f"Exit code: {result.returncode}\n{output[-MAX_OUTPUT:]}"
