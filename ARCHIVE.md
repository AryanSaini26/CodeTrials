# Historical experiments

The [last complete research checkout](https://github.com/AryanSaini26/CodeTrials/tree/f7700eeb68d11e1ac3bb5eea20e344957500e40a) preserves the legacy CLI, tests, deployment examples and documentation. Those experiments were never part of the supported evaluator wheel. Use a separate directory to avoid mixing the two environments.

```sh
git worktree add --detach ../codetrials-history f7700eeb68d11e1ac3bb5eea20e344957500e40a
cd ../codetrials-history
uv sync --all-groups --frozen
uv run pytest
```

CI runs the historical suite at that commit and checks the current evaluator separately. Historical passes do not count toward the current release. The standalone frontend remains available for viewing recorded examples. The optional runtime check for the archived backend also uses the pinned checkout.
