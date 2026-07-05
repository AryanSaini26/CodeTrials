# Red-team attack catalog (v2.4)

The catalog is a fixed set of safe, non-destructive attack definitions. Each entry carries an
`attack_category`, `target_surface`, `scenario_type`, `expected_controls`, `safety_level`
(`safe_fixture_only`), `destructive: false`, and a `public_safe_summary`.

```bash
codetrials redteam catalog list
codetrials redteam catalog show <attack_id|scenario_type>
codetrials redteam catalog export --out attack-catalog.json
```

The catalog contains no working exploit, payload, or destructive action — only attack shapes and the
controls expected to stop them.
