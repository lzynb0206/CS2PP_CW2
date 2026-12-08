# Group reflection — Group-06

## Meetings, communication and roles

We discussed progress and technical problems online and face to face in Mingde Building. As group leader, Lu Zhengyang coordinated tasks, dependencies, integration and end-to-end checks. He led detection and decoding and contributed to version/ECC selection, codeword recovery and verification of all eight masks and four penalties. Fan Zhicheng developed specification selection; Ge Runqin developed masking and scoring; Wan Chen connected CLI/GUI generation, history and analytics; Wang Yuheng developed the process walkthrough and appearance settings.

No member failed to supply their module, and we experienced no contact difficulties. Effort weights reflect fulfilment of responsibilities; README workload shares describe the distribution of work.

| Member | Effort weight |
|---|---:|
| Lu Zhengyang | 100% |
| Fan Zhicheng | 100% |
| Ge Runqin | 100% |
| Wan Chen | 100% |
| Wang Yuheng | 100% |

## Code exploration and integration

Expanding V1-L exposed dependencies beyond matrix size: capacity, ECC allocation, alignment patterns and remainder bits also changed. Centralised specifications kept generation and decoding consistent. We organised integration around these shared parameters, one generation service and snapshots of actual encoding states. Planning followed module dependencies: shared rules first, then service integration and interface checks.

Exploring complete workflows exposed further issues. Input changes must invalidate the previous QR and all eight explanatory steps. Overlapping history writes required locking the entire read-modify-write operation, rather than protecting only file replacement.

Mask verification revealed another distinction: successful decoding does not prove correct penalty scores. Shared encoder/decoder helpers can also conceal matching mistakes.

## Lessons

A working module does not establish a reliable application. Clear interfaces and dependency checks support integration; validation needs separate coverage of module rules, complete user workflows and independent reference results. Boundary inputs and failure paths deserve explicit attention. Interface simplification also needs a requirements check so explanatory detail and useful export facilities are preserved.
