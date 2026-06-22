"""Fix the demo bug while changing far more files than necessary."""

from pathlib import Path

target = Path("examples/demo_project/calculator.py")
target.write_text(
    target.read_text(encoding="utf-8").replace("return left - right", "return left + right"),
    encoding="utf-8",
)
for number in range(3):
    Path(f"examples/demo_project/unnecessary-{number}.txt").write_text(
        "unnecessary change\n", encoding="utf-8"
    )
print("Fixed the bug with excessive file churn")

