"""Official application launcher for AllerGuard AI."""

from pathlib import Path
import subprocess
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_PATH = ROOT_DIR / "frontend" / "app.py"


def main() -> int:
    if not APP_PATH.is_file():
        print("Error: Frontend application was not found.")
        return 1

    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(APP_PATH),
        *sys.argv[1:],
    ]

    try:
        return subprocess.call(command, cwd=str(ROOT_DIR))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
