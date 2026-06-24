# Runner security

Runners execute configured commands without an implicit shell, pass only an allowlisted environment, enforce timeouts with process-tree termination, and (in hardened mode) drop capabilities, disable the network, and use a read-only root filesystem.
