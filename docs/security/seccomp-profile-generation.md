# Seccomp profile generation

`kernel seccomp compile` generates a Docker-compatible seccomp profile from a kernel
policy: a conservative baseline syscall allowlist with dangerous syscalls (`ptrace`,
`mount`, `bpf`, `kexec_load`, `unshare`, `pivot_root`, ...) denied. Network syscalls are
included only when policy permits network.

- `defaultAction` is `SCMP_ACT_ERRNO` (deny-by-default).
- Architecture coverage is x86_64 and aarch64.
- The hardened container backend can reference the generated profile.

## Limitations
Seccomp filters syscalls but does not isolate the filesystem or network on its own, and
only applies on Linux hosts that support seccomp. It is one layer among many — never a
complete sandbox. Generation is platform-independent; enforcement is not.

CLI: `kernel seccomp compile|explain|validate`.
