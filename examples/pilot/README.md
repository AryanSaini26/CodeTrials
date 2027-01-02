# Did a trial change a decision?

Try [an upgrade review](https://github.com/AryanSaini26/CodeTrials/issues/51), [a traceback](https://github.com/AryanSaini26/CodeAtlas/issues/52) or [a fictional statement check](https://github.com/AryanSaini26/MyFinance/issues/76). Each thread explains the optional public reporting format. Do not share personal data. Plain text feedback without the marker stays out of the count.

Run from the repository root with Python 3.12. No token or local data files are needed.

```sh
python -m unittest discover -s examples/pilot
python examples/pilot/count.py
```

The script reads public GitHub comments in memory, counts explicit opt-ins by GitHub account within each project and outputs only aggregate numbers. It ignores declared bots, the project owner, members, collaborators and GitHub-identified contributors. It excludes incomplete pages by failing the run. It stores no account identifiers or cross-project history. Edits and deletions can change later counts.

- Completed includes supplied exercises and own tasks, excluding blocked attempts.
- Repeat accounts have completed reports on two or more UTC dates. This is a proxy. It cannot verify separate sessions.
- Own task and own decision changed exclude the supplied exercises. A change can be helpful or harmful.
- Blocked only counts accounts that reported an obstacle and never reported completion.

These columns overlap. This voluntary sample cannot establish audience size, independent identity or a conversion rate. Check public CI and upstream decisions separately. Keep these numbers separate from moderated usability results and benchmark reproductions.
