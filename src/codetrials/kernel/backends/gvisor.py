"""Tier 3 gVisor-compatible backend (``runsc``).

When gVisor's ``runsc`` runtime is registered with the container engine, this backend runs
cells under it for stronger syscall-level isolation. It is **experimental** and detected at
runtime: when ``runsc`` is absent the backend reports unavailability with setup
instructions and the test suite skips it. It never becomes a hard dependency.
"""

from __future__ import annotations

import shutil
from dataclasses import replace

from codetrials.kernel.backends.base import ExecutionCell, ExecutionCellSpec
from codetrials.kernel.backends.local_container import LocalContainerBackend
from codetrials.kernel.containers import build_container_config


def runsc_available() -> bool:
    return shutil.which("runsc") is not None


class GvisorBackend(LocalContainerBackend):
    backend_id = "gvisor-runsc"
    hardened = True

    def _record_container_config(self, spec: ExecutionCellSpec, cell: ExecutionCell) -> None:
        from codetrials.kernel.store import save_artifact

        config = build_container_config(spec.workspace_root, spec.policy, hardened=True)
        # Insert the gVisor runtime selector at the front of the run arguments.
        args = list(config.args)
        run_index = args.index("run") + 1 if "run" in args else 1
        args[run_index:run_index] = ["--runtime", "runsc"]
        gvisor_config = replace(config, args=tuple(args))
        save_artifact(
            spec.repo_root, cell.cell_id, "container-config.json", gvisor_config.to_dict()
        )


def gvisor_instructions_markdown() -> str:
    return (
        "# gVisor (runsc) backend\n"
        "\n"
        "The `gvisor-runsc` backend runs execution cells under gVisor's `runsc` runtime, "
        "which intercepts syscalls in userspace for a much smaller kernel attack surface "
        "than a standard container.\n"
        "\n"
        "**Status: experimental.** It is never required for the CodeTrials test suite; the "
        "kernel falls back to `local-sim` when `runsc` is unavailable.\n"
        "\n"
        "## Setup\n"
        "\n"
        "1. Install gVisor following https://gvisor.dev/docs/user_guide/install/.\n"
        "2. Register the runtime with Docker (`/etc/docker/daemon.json`):\n"
        "   ```json\n"
        '   { "runtimes": { "runsc": { "path": "/usr/local/bin/runsc" } } }\n'
        "   ```\n"
        "3. Restart Docker and verify with `docker run --runtime=runsc --rm hello-world`.\n"
        "4. Confirm CodeTrials detects it: `codetrials kernel backends doctor gvisor-runsc`.\n"
        "\n"
        "## Limitations\n"
        "\n"
        "- Some syscalls are unimplemented in gVisor; certain build tools may not run.\n"
        "- Performance overhead is higher than a native runtime.\n"
        "- gVisor reduces, but does not eliminate, container-escape risk.\n"
    )
