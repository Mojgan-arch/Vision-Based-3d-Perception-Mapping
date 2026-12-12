# Third-party notices

Reviewed against official sources on 2026-12-12. Dependencies are referenced, not bundled as executables or vendored implementations.

| Component | Recorded version | License / source |
|---|---|---|
| COLMAP | 4.2.1 | BSD-3-Clause; [tagged copyright/license](https://github.com/colmap/colmap/blob/4.2.1/COPYING.txt) |
| Brush | 0.3.0 | Apache-2.0; [tagged license](https://github.com/ArthurBrussee/brush/blob/v0.3.0/LICENSE) |
| ETH3D Pipes | High-resolution multi-view data | CC BY-NC-SA 4.0; [dataset source](https://www.eth3d.net/) |

COLMAP and Brush distributions contain their own dependency notices; retain them when installing or separately redistributing those distributions. None of their executables or source files has been copied here. Python dependency license metadata is recorded in [dependency metadata](docs/results/dependency_metadata.json); installed packages themselves are excluded.

The optional legacy `src/gaussian.py` adapter calls PyTorch/gsplat only when explicitly selected. Those libraries are not included, installed, or part of the verified Brush profile. Their licensing and compatible builds require separate review before distributing an alternative backend environment.

ETH3D adaptations are identified in [assets/ATTRIBUTION.md](assets/ATTRIBUTION.md), with attribution, transformation notes and the original license link. They are subject to those data terms independently of source code. No blanket open-source license is assigned to project-owned code, documentation or original diagrams: publication rights and license choice remain pending owner confirmation.
