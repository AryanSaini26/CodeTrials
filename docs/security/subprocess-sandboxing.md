# Subprocess sandboxing

Commands run in detached Git worktrees. The hardened Docker sandbox adds cap-drop ALL, no-new-privileges, read-only rootfs, tmpfs, pid/mem/cpu limits, and `--network none`. Docker is not a perfect boundary; do not run fully untrusted code without additional isolation.
