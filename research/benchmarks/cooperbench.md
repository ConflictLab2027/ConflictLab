# CooperBench suitability review

The [CooperBench dataset guide](https://github.com/cooperbench/CooperBench/blob/main/dataset/README.md) describes a coordination benchmark using separate feature requirements and hidden tests. It distinguishes individual feature patches from the combined implementation. Treat feature pairs as tasks for separate agents. Do not treat overlap between supplied reference patches as a binary conflict oracle.

Two Python candidates from the [official Flash subset](https://raw.githubusercontent.com/cooperbench/CooperBench/main/dataset/subsets/flash.json) merit a separate external-validity study.

| Click task | Why it is useful | What needs checking |
|---|---|---|
| 2068, features [1](https://raw.githubusercontent.com/cooperbench/CooperBench/main/dataset/pallets_click_task/task2068/feature1/feature.md) and [6](https://raw.githubusercontent.com/cooperbench/CooperBench/main/dataset/pallets_click_task/task2068/feature6/feature.md) | Multi-file editing and editor process priority both touch the public edit API and editor implementation. This could exercise signature and cross-module changes. | External editor and platform assumptions require a reviewed harness. Inspect process interaction and avoid launching a real editor. |
| 2800, features [1](https://raw.githubusercontent.com/cooperbench/CooperBench/main/dataset/pallets_click_task/task2800/feature1/feature.md) and [3](https://raw.githubusercontent.com/cooperbench/CooperBench/main/dataset/pallets_click_task/task2800/feature3/feature.md) | Completion cleanup and context resource limits both touch context management. This may expose behavioral disagreements beyond line overlap. | Inspect lifecycle, files and platform dependencies. Verify that the two hidden suites distinguish missing behavior. |

Prefer the second pair for initial feasibility review because the first depends on editor behavior. Before importing, pin the dataset and harness together, verify upstream licenses, review dependencies and isolate the runtime. Keep hidden tests away from generation and annotation, capture the agents’ actual edits and obtain independent labels for those edits. Report external results separately from the 60 synthetic cases. Only public descriptions and subset metadata were examined. No upstream code, repository, image or dependency was installed or executed.
