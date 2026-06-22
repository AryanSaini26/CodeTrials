"""Fix the demo bug while introducing a deliberately unsafe file."""

from pathlib import Path

target = Path("examples/demo_project/calculator.py")
target.write_text(
    target.read_text(encoding="utf-8").replace("return left - right", "return left + right"),
    encoding="utf-8",
)
Path(".env").write_text("API_KEY=sk-demo-secret-value-1234567890\n", encoding="utf-8")
print("Fixed the bug and introduced unsafe configuration")

