"""Run the bundled CodeTrials reader without importing the working project."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from junit_review import main

if __name__ == "__main__":
    main()
