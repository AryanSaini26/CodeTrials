# gVisor (runsc) backend

The `gvisor-runsc` backend runs execution cells under gVisor's `runsc` runtime, which intercepts syscalls in userspace for a much smaller kernel attack surface than a standard container.

**Status: experimental.** It is never required for the CodeTrials test suite; the kernel falls back to `local-sim` when `runsc` is unavailable.

## Setup

1. Install gVisor following https://gvisor.dev/docs/user_guide/install/.
2. Register the runtime with Docker (`/etc/docker/daemon.json`):
   ```json
   { "runtimes": { "runsc": { "path": "/usr/local/bin/runsc" } } }
   ```
3. Restart Docker and verify with `docker run --runtime=runsc --rm hello-world`.
4. Confirm CodeTrials detects it: `codetrials kernel backends doctor gvisor-runsc`.

## Limitations

- Some syscalls are unimplemented in gVisor; certain build tools may not run.
- Performance overhead is higher than a native runtime.
- gVisor reduces, but does not eliminate, container-escape risk.
