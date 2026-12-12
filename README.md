# Vision-Based 3D Perception & Mapping

A reproducible Python integration of **COLMAP Structure from Motion** and **Brush 3D Gaussian Splatting**, evaluated on 14 real ETH3D Pipes photographs. The project connects calibrated multi-view imagery, estimated camera poses, sparse geometry and view-dependent rendering, with explicit provenance and quantitative evaluation.

## Project Demonstration

Watch the original ETH3D Pipes input images followed by interactive exploration of the reconstructed 3D Gaussian Splatting model in Brush. The recording includes close-up views and visible reconstruction artifacts; it demonstrates offline reconstruction viewing, not robot localization or real-time SLAM.

[![Watch the ETH3D Pipes project demonstration](assets/pipes_demo_thumbnail.jpg)](assets/pipes_demo.mp4)

[Watch or download the demonstration](assets/pipes_demo.mp4) · 35 seconds · H.264 MP4 · 3.55 MB · silent

ETH3D-derived footage: [dataset credit and CC BY-NC-SA 4.0 terms](assets/ATTRIBUTION.md). See [recording details and publication review](docs/DEMO.md).

<!-- GITHUB_HOSTED_DEMO: After explicit publication approval and repository creation,
upload assets/pipes_demo.mp4 using GitHub's attachment interface. Paste the actual
GitHub-generated video URL here, alone in its own paragraph, and verify the inline
player in Preview. Keep the clickable thumbnail as a fallback. No URL exists yet. -->

**Local publication candidate:** source ownership and publication licensing require confirmation. No project-wide open-source license has been assigned. See [publication eligibility](docs/PUBLICATION_ELIGIBILITY.md).

![Pipeline architecture](assets/architecture.svg)

## Motivation and technical objectives

Industrial scenes contain repeated structures, reflective pipes and weakly textured surfaces that challenge visual reconstruction. This project investigates how preparation, calibrated SfM and Gaussian model capacity affect registration, rendering and pose consistency. Its objectives are to preserve input data, estimate fresh poses and sparse points, integrate an external Gaussian trainer, and compare saved results under an explicit evaluation protocol.

The Python contribution is orchestration, calibration conversion, dataset preparation, integrity checks, training integration, visualization and evaluation. **COLMAP implements SIFT, matching, triangulation and bundle adjustment; Brush implements the selected Gaussian optimization and rendering.** This repository does not reimplement those algorithms.

## Architecture and processing workflow

```mermaid
---
title: Vision-Based 3D Perception & Mapping
---
%%{init: {"theme":"base","fontFamily":"Arial","htmlLabels":true,"markdownAutoWrap":false,"themeVariables":{"fontFamily":"Arial, sans-serif","fontSize":"22px","primaryColor":"#D7E3ED","primaryTextColor":"#1F2937","primaryBorderColor":"#94A3B8","lineColor":"#64748B","background":"#E5E7EB","clusterBkg":"#E5E7EB","clusterBorder":"#E5E7EB","titleColor":"#1F2937"},"flowchart":{"htmlLabels":true,"nodeSpacing":28,"rankSpacing":30,"padding":18,"wrappingWidth":800,"curve":"linear"}}}%%
flowchart TB
  subgraph WORKFLOW[" "]
    direction TB
    subgraph INPUTS[" "]
      direction LR
      A["Multi-view RGB<br/>images"] --> B["Data<br/>preparation"]
    end
    C["Supplied calibration<br/>Scaled intrinsics"]
    subgraph COLMAP["COLMAP"]
      direction TB
      subgraph FEATURES[" "]
        direction LR
        D["SIFT feature<br/>extraction"] --> E["Feature<br/>matching"]
      end
      FEATURES --> F["Structure from<br/>Motion"]
    end
    INPUTS --> C --> COLMAP
    COLMAP --> G["Estimated camera poses<br/>Pose estimation"]
    COLMAP --> H["Sparse point cloud<br/>Triangulation"]
    H --> I["Gaussian<br/>initialization"]
    G ---> J["Brush Gaussian<br/>Splatting"]
    I --> J
    J --> K["3D visualization<br/>and evaluation"]
  end
  classDef sfm fill:#D7E3ED,stroke:#94A3B8,stroke-width:2px,color:#1F2937,font-size:22px,font-weight:600,font-family:Arial;
  classDef gaussian fill:#CCE2E0,stroke:#94A3B8,stroke-width:2px,color:#1F2937,font-size:22px,font-weight:600;
  class A,B,C,D,E,F,G,H sfm;
  class I,J,K gaussian;
  style WORKFLOW fill:#E5E7EB,stroke:#E5E7EB,color:#1F2937,font-size:24px,font-weight:600
  style FEATURES fill:#E5E7EB,stroke:#E5E7EB
  style INPUTS fill:#E5E7EB,stroke:#E5E7EB
  style COLMAP fill:#E5E7EB,stroke:#94A3B8,stroke-width:2px,color:#1F2937,font-size:22px,font-weight:600
  linkStyle default stroke:#64748B,stroke-width:3px;
```

Pose estimation and triangulation are coupled inside COLMAP SfM; the diagram separates their outputs for clarity. Calibration is supplied and scaled, not newly measured. Reference poses are used for evaluation only.

The CLI executes `inspect → prepare → sfm → train → visualize → evaluate`. Completed stages have SHA-256 inventories; resume rejects changed inputs, source, configuration or artifacts. See [architecture](docs/ARCHITECTURE.md) and the [function walkthrough](docs/CODE_WALKTHROUGH.md).

## Technologies and installation

The recorded environment is native Windows x86-64, Python **3.12.10**, COLMAP **4.2.1** (CPU build), Brush **0.3.0**, and a working Vulkan GPU driver. NumPy, Pillow and scikit-image support preparation and evaluation; SciPy is a locked transitive dependency. Exact recorded versions are preserved in [requirements.lock.txt](requirements.lock.txt). No third-party executable is bundled.

1. Obtain Python from the [official Python downloads](https://www.python.org/downloads/). Use the recorded version for closest reproduction.
2. Obtain [COLMAP 4.2.1](https://github.com/colmap/colmap/releases/tag/4.2.1) and [Brush 0.3.0](https://github.com/ArthurBrussee/brush/releases/tag/v0.3.0) from their official releases. Compare the archives with [tools.lock.json](configs/tools.lock.json), which retains recorded SHA-256 digests and sizes. Place COLMAP at `tools/colmap-4.2.1/bin/colmap.exe` and Brush at `tools/brush-0.3.0/brush_app.exe`, or edit the configuration executable paths.
3. After approving dependency installation on your machine, run from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

These are instructions, not installation actions performed during preparation. The historical lock records an existing environment; availability of every pinned wheel on a clean machine has not been tested. Windows `tar` with 7z support is required for archive inputs. The Brush path uses Vulkan; CUDA Toolkit, ROS2, Docker and WSL are not required. GPU sampling uses `nvidia-smi` when available; it is not a hard memory cap. See [dependencies](docs/DEPENDENCIES.md).

## Dataset and execution

ETH3D Pipes contains 14 RGB photographs, supplied intrinsics and reference poses. Download the high-resolution Pipes JPG archive from [ETH3D](https://www.eth3d.net/datasets) separately and place `pipes_dslr_jpg.7z` under `Datasets/ETH3D_Pipes/`. The expected archive layout and usage terms are in [DATASET.md](DATASET.md). Complete datasets, models and checkpoints are excluded.

Run all commands from this repository's root. The following commands perform real reconstruction/training when you choose to execute them; they were **not** run during repository preparation:

```powershell
# Establish the baseline required by the fixed-target profiles.
.\run_pipeline.cmd --dataset Datasets/ETH3D_Pipes --config configs/poc_colmap_brush_calibrated.json --run-id colmap_brush_calibrated --stages all
# Fresh improved SfM and 960-pixel Gaussian training.
.\run_pipeline.cmd --dataset Datasets/ETH3D_Pipes --config configs/phase2_progressive.json --run-id phase2_progressive --stages all
# Reuse the verified progressive SfM; train a separate 1280-pixel model.
.\run_pipeline.cmd --dataset Datasets/ETH3D_Pipes --config configs/phase2_improved.json --run-id phase2_improved --stages all
```

Use fresh run IDs on subsequent experiments and update `train.evaluation_reference` and `sfm.reuse_run` to the corresponding completed runs. To resume an unchanged run, repeat its command with `--resume`. Never rewrite manifests to make an older run pass current-source verification. The supplied historical runs are evidence, not resumable artifacts bundled with this repository.

For new captures, copy [new_dataset.json](configs/new_dataset.json), configure images/calibration and tools, and choose a new dataset/run ID. Remove fixed-evaluation or reuse references when not applicable. Optional experimental gsplat code remains for source continuity and the shared split utility; it is unvalidated and outside the supported installation profile.

## Experimental methodology and quantitative results

Three saved experiments share the same three 640×426 evaluation target images and pixel intrinsics. Gaussian training excludes those views; **SfM uses all photographs**. Extra registered views enter training in the later runs. This is a fixed-target comparison, not a fully unseen-image SfM benchmark or a controlled ablation. See [methodology](docs/METHODOLOGY.md) and [evaluation](docs/EVALUATION.md).

| Measurement | Baseline | Progressive | High-detail |
|---|---:|---:|---:|
| Registered cameras | 11/14 | 14/14 | 14/14 |
| Sparse points | 924 | 21,782 | 21,782 (reused) |
| Training iterations | 1,500 | 5,000 | 15,000 |
| Training long edge (px) | 640 | 960 | 1,280 |
| Gaussians | 1,562 | 200,000 | 350,000 |
| SH degree | 0 | 2 | 3 |
| Mean PSNR (dB) | 18.82823 | 18.47093 | 18.41007 |
| Mean SSIM | 0.71460 | 0.81539 | 0.80682 |
| Reprojection at 1600 px (px) | 0.42594 | 0.20430 | 0.20430 |
| Aligned mean rotation error, common 11 cameras (degrees) | 0.39695 | 0.03813 | 0.03813 |

Values come from saved reports, with exact values in [comparison.json](docs/results/comparison.json). Improved visual detail and SSIM do **not** imply improved PSNR or validated physical geometry. The progressive run scored better than the high-detail run on both held-out image metrics. Neither sparse points nor Gaussian centers are validated surfaces.

![Recorded evaluation metrics](assets/metrics.svg)

## Visualization and demonstration

The [asset gallery](assets/README.md) contains a 14-image overview, real target/render comparisons, and sparse-cloud/camera projections made from recorded outputs. These are static evidence, not an interactive SLAM demonstration. ETH3D-derived visual assets carry separate attribution and noncommercial/share-alike conditions.

![Recorded target and three rendered results](assets/comparison_1.jpg)

After your own run, open `outputs/ETH3D_Pipes/<run>/visualize/index.html`. To inspect its Gaussian model:

```powershell
.\launch_viewer.cmd outputs/ETH3D_Pipes/phase2_progressive/train/gaussians.ply
```

The recorded [project demonstration](assets/pipes_demo.mp4) shows input imagery and interactive Brush model inspection. Its source, encoding, privacy-review scope and future GitHub player instructions are documented in [docs/DEMO.md](docs/DEMO.md).

## Current limitations and future development

Results cover one small scene. Reflective surfaces, weak texture, streaks and floaters remain challenging. Camera-reference scale is not independently certified in metres, and laser-scan accuracy/completeness has not been evaluated. Changes in resolution, features, training-view count and model capacity prevent attributing gains to a single factor. Brush PLY warm starts do not preserve optimizer state; mid-training interruption recovery remains unvalidated. Native Windows is the supported execution profile; cross-platform execution and clean-machine end-to-end reproduction are untested.

Future work could evaluate more scenes, control individual variables, assess calibrated geometry against reference scans and study localization interfaces. These are proposed extensions, not implemented capabilities.

## References and attribution

- Schöps et al., *A Multi-View Stereo Benchmark with High-Resolution Images and Multi-Camera Videos*, CVPR 2017: [ETH3D](https://www.eth3d.net/).
- [COLMAP](https://colmap.github.io/): external SfM implementation; see its documentation for the underlying SfM publications.
- [Brush](https://github.com/ArthurBrussee/brush): external Gaussian trainer and renderer.
- [3D Gaussian Splatting for Real-Time Radiance Field Rendering](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/): background algorithm reference; the title does not imply real-time performance was measured here.
- [Third-party notices](THIRD_PARTY_NOTICES.md), [asset attribution](assets/ATTRIBUTION.md), and [verification results](docs/VERIFICATION.md).
