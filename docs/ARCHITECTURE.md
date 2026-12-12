# Architecture

`run_pipeline.py` delegates to `src.pipeline.main`. Its six stage handlers share a `Context` containing dataset, configuration, run directory and log directory. Inputs and outputs must be disjoint. Source, input and configuration signatures bind a run to its execution conditions. Per-stage artifact inventories make completion and resumption verifiable.

| Stage | Module | Inputs | Outputs |
|---|---|---|---|
| inspect | archives | archive directory | member/size/hash report |
| prepare | prepare | archives, image/calibration configuration | resized RGB images, dataset manifest |
| sfm | sfm, model | images and optional shared intrinsics | scene.json, cameras.json, sparse.ply, COLMAP artifacts |
| train | training, brush, fixed_evaluation | reconstructed scene, optional baseline targets | trainer dataset, Gaussian PLY, rendered holdouts, training/split reports |
| visualize | visualize | scene and optional training outputs | static HTML and XY/XZ/YZ diagrams |
| evaluate | evaluate | scene, saved targets/renders | metrics.json |

COLMAP performs feature extraction, geometric matching, incremental registration, triangulation, bundle adjustment and undistortion. The adapter checks CLI options against tool help, selects the component with the most registered images and validates image/calibration dimensions. `existing` imports a text model with explicit imported provenance. `reuse_run` requires an intact completed SfM stage and records that no fresh SfM occurred.

Brush receives either a COLMAP text dataset or separate training/validation transforms for fixed evaluation. Initial points must have observations in at least two training views. Names are flattened uniquely to prevent render collisions. The adapter checks checkpoints, expected renders and image dimensions before declaring completion.

The legacy gsplat adapter is preserved because the Brush adapter and tests depend on its deterministic `split_views` helper. Its optional GPU imports occur inside functions; importing the public package does not initialize CUDA. It is not the selected or validated backend.

Paths in distributed configurations are relative to the repository working directory. Generated run manifests intentionally record resolved local paths to support local provenance; review/sanitize copies before sharing them. Do not edit historical stage artifacts. The public evidence exports are explicitly separate from resumable runs.

See [function locations](CODE_WALKTHROUGH.md), [architecture graphic](../assets/architecture.svg), and [execution instructions](../README.md).


## Workflow diagram source

The README uses the centered, compact [SVG representation](../assets/architecture.svg) to keep both diagrams at 600 pixels wide. GitHub renders Mermaid in a separate iframe; the original editable Mermaid source is preserved below. Both representations retain the same processing stages and coupled SfM outputs.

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
