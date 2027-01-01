# M13 v1 study protocol

This engineering pilot checks whether the methods can be compared on identical inputs. Human verification, sign-off, formal evaluation and generalization claims are pending.

## Questions and units

1. For each pair, when does standalone Git textual merging flag a conflict, and when does the existing structured detector flag one? Inspect discordant cases by family.
2. With the same local model, inputs, seed and output budget, does adding AST findings and dependency edges change the fraction of complete, syntactically valid packages or exact reference AST matches?
3. How stable are predictions, generated packages and wall times across repetitions? Treat runs within a case as paired repeated measures. Do not count repeats as new scenarios.

The unit is one common Python package snapshot plus two task descriptions and two complete edited snapshots. Include deterministic integer behavior, distinct edits, no third-party dependencies, the same paths across versions and an explicit combined acceptance test. Exclude ambiguous requirements, network or file side effects, binary inputs, path changes and non-Python languages. The controlled corpus has ten examples per family. Cases include overlapping expressions, deletion versus modification, signatures, provider changes with new consumers, multi-file class edits and independent edits in shared or separate files. The 50 to 10 class imbalance, small packages and reused templates intentionally stress reconciliation. The cases are correlated and do not represent production prevalence.

## Pilot design

- Run Git and the production AST/change/conflict engines twice for all 60 cases. Trivial three-way file merges use identity checks. Otherwise run git merge-file -p on temporary files in A, base, B order. A nonzero conflict count in any file predicts conflict. AST review predicts conflict and clear predicts compatible. Incomplete results and tool errors remain unclassified. Keep raw outputs.
- Probe both resolution methods twice on 6d309fd33585 (one overlapping expression) and c0e03e14de96 (one cross-module dependency). These are purposively chosen workflow probes. Seed 42 then 43, reversed method order on alternating trials and cases. Hold all generation settings constant including schema, except for the AST evidence appended to the assisted prompt. No label, family, reference or test in either prompt. Local model calls only. No retries. Record incomplete and malformed responses separately. No execution of generated code.
- Compare the full set of paths and parsed ASTs without source positions. A structural mismatch can be a valid solution. A structural match is not a runtime test. Acceptance tests here exercise only the fixed authored reference packages. Two examples cannot establish model performance. Warm-up, caching, prompt lengths, shared hardware and backend nondeterminism can affect comparisons.

## Label integrity

See [the review record](../ground_truth/README.md). The original and blind review are fixed before detector comparisons. A different adjudication requires a new version and separate rerun. Do not tune labels to any detector. The pilot uses AI-reviewed v1 labels. Reserve formal evaluation for a separately approved protocol and human sign-off.
