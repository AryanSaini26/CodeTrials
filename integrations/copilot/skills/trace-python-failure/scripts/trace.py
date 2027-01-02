"""Run the bundled Stratum investigator without importing the working project."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stratum_trace.investigation.command import main

if __name__ == "__main__":
    main(prog="trace.py")
