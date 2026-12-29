# Find an earlier proposal

Run from the CodeTrials checkout with the project environment active. This reader uses GitHub CLI in read-only mode. It reads up to 50 matches across open, closed and merged pull requests. Use a local snapshot for repeatable comparisons.

```sh
python tools/find_proposals.py --repo huggingface/sentence-transformers --search InformationRetrievalEvaluator --term ndcg
```

Check the author, exact revision and linked discussions. A closing phrase in the body ranks first when you pass an issue number. The optional term looks in the title and body. The optional path matches one exact filename. Search results can miss older conversations, renamed files and long comment threads. Treat the results as leads. A path overlap or a closed proposal alone says nothing about which behavior to keep.

## Compare specific revisions

Save a snapshot once with GitHub CLI. This file can include discussion text and private repository details. Keep it local.

```sh
gh pr list --repo huggingface/sentence-transformers --state all --limit 50 \
  --search InformationRetrievalEvaluator \
  --json number,title,state,url,headRefOid,author,files,body,comments,reviews,createdAt,closedAt > proposals.json
python tools/find_proposals.py --repo huggingface/sentence-transformers \
  --snapshot proposals.json --term ndcg
```

If both proposals appear in your snapshot, select the pair and supply a small JSON input. The tool preserves author credit, titles and head revisions. It does not fetch or execute patches.

```sh
printf '%s\n' '{"mrr_at_k":[3,1],"ndcg_at_k":[],"accuracy_at_k":[],"map_at_k":[],"precision_recall_at_k":[]}' > case.json
python tools/find_proposals.py --repo huggingface/sentence-transformers \
  --snapshot proposals.json --pair 4692 4716 \
  --version retrieval@6873c4852 --input case.json > comparison.json
```

This produces an **input**. Both outcomes are intentionally absent. Add paired observations to the case or use two trusted adapters in the [comparison guide](../examples/compare/README.md). Pick a contract version deliberately. Only reviewed decisions for the same scope, version and input should inform a new regression test.

For a local example with both outcomes supplied, run the following command.

```sh
codetrials compare-fixes examples/compare/retrieval.json --json
```
