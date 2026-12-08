# Group reflection — Group-06

## Meetings, communication and roles

We discussed the project online and face to face in Mingde Building. Lu Zhengyang coordinated integration and decoding; Fan Zhicheng focused on version/ECC selection; Ge Runqin on masks; Wan Chen on history/analytics; and Wang Yuheng on the process walkthrough, with additional appearance work. No member failed to supply their module, and no contact difficulty was reported.

All members' effort weights are 100%. The workload shares in README measure distribution of work, not whether members fulfilled their responsibilities.

| Member | Effort weight |
|---|---:|
| Lu Zhengyang | 100% |
| Fan Zhicheng | 100% |
| Ge Runqin | 100% |
| Wan Chen | 100% |
| Wang Yuheng | 100% |

## Exploration and integration

The development record shows incremental delivery: history and masks on 12 November, decoding and version/ECC support on 15 November, then visual steps on 5 December. These are implementation dates.

Shared specifications connected encoding and decoding; one generation service connected CLI/GUI requests to history. Visual snapshots then reused actual encoding states. These boundaries helped integrate features, but shared helpers also meant matching mistakes could escape internal round-trip tests.

Commit `ec54495` records a concrete problem: overlapping history writes could be rejected, while failed repeat demonstrations retained obsolete images. Waiting for the lock and removing stale output addressed both cases. This showed why testing one successful request was insufficient for integration.

## Reflection and future practice

Cleanup removed reference fixtures, and interface simplification removed step-image export. These changes made the repository smaller but reduced verification coverage and functionality. Future planning should track requirements alongside proposed deletions, preserve independent tests, agree interfaces before parallel development, and review the complete application after every merge. We should also retain dated discussion notes and identifiable branch-review records, so collaboration is evidenced as clearly as functionality.
