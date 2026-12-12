# Publication eligibility — local preparation only

| Material | Local decision | Before publication |
|---|---|---|
| Project Python, tests and integration configs | Selected and retained for review | Confirm authorship, university/employer/project rights and permission to publish; choose a source license explicitly |
| Original documentation and architecture/metric diagrams | Prepared locally | Include in the same ownership review; no blanket license assigned |
| ETH3D-derived images and camera/cloud projections | Lightweight adaptations only, attributed separately | Confirm intended use complies with CC BY-NC-SA 4.0, including noncommercial purpose and share-alike requirements |
| COLMAP / Brush implementations and binaries | Not distributed | Install separately; retain their upstream notices |
| Historical numeric reports and hash manifests | Selected, paths sanitized where indicated | Preserve provenance; no claim that current source is identical to executed historical source |
| Original internal notes, logs, backups and private documents | Excluded | Do not upload them |

The source's internal instructions establish project context but do not establish publication ownership. No LICENSE file has been created and no university-related code has been relicensed. This is a technically prepared local candidate, **not an unconditional legal clearance for publication**.

Official sources checked on 2026-12-12: [ETH3D terms](https://www.eth3d.net/), [CC BY-NC-SA 4.0 conditions](https://creativecommons.org/licenses/by-nc-sa/4.0/), [COLMAP 4.2.1 license](https://github.com/colmap/colmap/blob/4.2.1/COPYING.txt), [Brush 0.3.0 license](https://github.com/ArthurBrussee/brush/blob/v0.3.0/LICENSE). Public availability alone was not treated as redistribution permission.

Private preparation scripts and the exact local-path report live in ignored `.publication/`. The public files use source-relative provenance paths. Generated future run outputs/logs can contain absolute machine paths and should remain excluded. Full datasets, Gaussian PLYs, checkpoints, binaries, environment folders and archived private material are excluded by selection and `.gitignore`.
