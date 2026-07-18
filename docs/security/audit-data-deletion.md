# Audit data deletion

Managed private audit material is local, gitignored, exportable, and deletable. Cleanup validates
managed paths, rejects symlinks and traversal, and never deletes unrelated repository content.

