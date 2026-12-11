# Group reflection — Group-06

## Meetings, communication and roles

We met on 25 November, 2 December and 8 December 2026. We discussed progress and technical problems both online and in person at Mingde Building. Lu Zhengyang led image detection and decoding, contributed to developing version/ECC selection, codeword recovery, eight masks and four penalty rules, and coordinated responsibilities, dependencies and integration as group leader.

Fan Zhicheng primarily developed specification selection and capacity handling; Ge Runqin developed masking and scoring; Wan Chen developed shared generation, history and analytics; Wang Yuheng developed the process walkthrough and appearance settings. We combined individual responsibilities with joint development and integration. No member failed to supply their module, and we experienced no contact difficulties.

| Member | Effort weight |
|---|---:|
| Lu Zhengyang | 100% |
| Fan Zhicheng | 100% |
| Ge Runqin | 100% |
| Wan Chen | 100% |
| Wang Yuheng | 100% |

## Code exploration and integration

Expanding V1-L changed capacity, ECC allocation, alignment patterns and remainder bits, not just matrix size. Shared specifications connected generation, decoding and capacity feedback. We developed shared rules before integrating services and interfaces.

Complete workflows exposed problems that isolated modules could miss. Editing input must invalidate the previous QR and all eight explanatory steps. Overlapping history writes required locking the complete read-modify-write operation. Mask development also showed that successful decoding cannot prove correct penalty scores.

## Lessons

We learned that a working module is only the starting point: its outputs, downstream processing and interface displays must agree. Shared definitions helped us understand each other's code.

Boundary inputs, failures and repeated actions revealed problems beyond ordinary successful examples. Internal round trips check consistency; independent references help establish correctness. We also learned that agreeing parameter meanings early and tracing data together makes collaboration more effective than resolving mismatches only at final integration.
