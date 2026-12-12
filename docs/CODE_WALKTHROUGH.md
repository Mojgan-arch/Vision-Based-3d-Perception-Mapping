# Code walkthrough

Function links below are generated from the destination Python AST. Lines refer to this prepared version. Module relationships are described in [architecture](ARCHITECTURE.md); mathematical conventions in [methodology](METHODOLOGY.md).

## __init__.py

Native Windows reconstruction pipeline.

| Function | Contract / implementation role |
|---|---|

## archives.py

Use Windows bsdtar; no package installation or automatic downloads.

| Function | Contract / implementation role |
|---|---|
| [inspect_archive](../src/archives.py#L8) | Internal helper; see linked implementation for arguments and returned values. |
| [inspect](../src/archives.py#L28) | Internal helper; see linked implementation for arguments and returned values. |
| [extract](../src/archives.py#L42) | Internal helper; see linked implementation for arguments and returned values. |

## brush.py

Adapter for official Brush 0.3.0 Windows binaries (WebGPU, no CUDA toolkit).

| Function | Contract / implementation role |
|---|---|
| [ply_count](../src/brush.py#L12) | Internal helper; see linked implementation for arguments and returned values. |
| [prepare_brush_dataset](../src/brush.py#L26) | Create flat image names, scaled cameras and training-supported sparse initialization. |
| [train](../src/brush.py#L73) | Execute the explicitly configured backend, validating inputs and exports. |

## common.py

JSON, SHA-256, path validation and monitored subprocess utilities.

| Function | Contract / implementation role |
|---|---|
| [read_json](../src/common.py#L10) | Internal helper; see linked implementation for arguments and returned values. |
| [write_json](../src/common.py#L14) | Internal helper; see linked implementation for arguments and returned values. |
| [sha256](../src/common.py#L22) | Internal helper; see linked implementation for arguments and returned values. |
| [safe_relative](../src/common.py#L30) | Internal helper; see linked implementation for arguments and returned values. |
| [disjoint](../src/common.py#L41) | Internal helper; see linked implementation for arguments and returned values. |
| [inventory](../src/common.py#L108) | Internal helper; see linked implementation for arguments and returned values. |
| [__init__](../src/common.py#L48) | Internal helper; see linked implementation for arguments and returned values. |
| [command](../src/common.py#L58) | Validate or execute an external command with captured diagnostics. |

## evaluate.py

Compute pinhole reprojection residuals and saved-image quality metrics.

| Function | Contract / implementation role |
|---|---|
| [reprojection](../src/evaluate.py#L9) | Project observed 3D points with K[R/t]; return mean/RMS pixel residuals. |
| [image_metrics](../src/evaluate.py#L32) | Compare equal-sized RGB arrays using normalized MSE, PSNR and Gaussian-window SSIM. |
| [evaluate](../src/evaluate.py#L49) | Aggregate scene and saved-image measurements into a JSON report. |

## fixed_evaluation.py

Freeze reference holdout images and intrinsics; use the NEW estimated extrinsics.

| Function | Contract / implementation role |
|---|---|
| [frame](../src/fixed_evaluation.py#L11) | Convert COLMAP world-to-camera extrinsics to OpenGL camera-to-world coordinates. |
| [prepare_fixed](../src/fixed_evaluation.py#L21) | Copy verified baseline targets/intrinsics while using current estimated extrinsics. |

## gaussian.py

Bounded SH0 anisotropic Gaussian optimization using real gsplat CUDA rasterization.

Minimal proof of concept: fixed sparse initialization, no densification. Not a
replacement for a validated production trainer. GPU execution requires approval
and installation of a mutually compatible torch/gsplat CUDA build.

| Function | Contract / implementation role |
|---|---|
| [split_views](../src/gaussian.py#L15) | Deterministically hold out every nth sorted view, retaining at least two training views. |
| [dependencies](../src/gaussian.py#L27) | Internal helper; see linked implementation for arguments and returned values. |
| [render](../src/gaussian.py#L41) | Internal helper; see linked implementation for arguments and returned values. |
| [load_target](../src/gaussian.py#L52) | Internal helper; see linked implementation for arguments and returned values. |
| [export_gaussians](../src/gaussian.py#L58) | Internal helper; see linked implementation for arguments and returned values. |
| [train](../src/gaussian.py#L74) | Execute the explicitly configured backend, validating inputs and exports. |

## model.py

COLMAP text models. Quaternion order w,x,y,z; world-to-camera x=R X+t.

| Function | Contract / implementation role |
|---|---|
| [rotation](../src/model.py#L7) | Return a world-to-camera rotation matrix from a normalized wxyz quaternion. |
| [read_model](../src/model.py#L18) | Internal helper; see linked implementation for arguments and returned values. |
| [intrinsic](../src/model.py#L62) | Return the 3x3 pinhole intrinsic matrix; reject distorted camera models. |
| [camera_matrix](../src/model.py#L75) | Return the homogeneous world-to-camera transform [R / t]. |
| [resize_model](../src/model.py#L83) | Scale pixel intrinsics and observations in place for per-image target sizes. |
| [export_ply](../src/model.py#L101) | Internal helper; see linked implementation for arguments and returned values. |
| [write_model](../src/model.py#L109) | Export the neutral scene to standard COLMAP text, preserving track indices. |
| [export_scene](../src/model.py#L130) | Validate image dimensions indirectly through calibration and export poses, points and provenance. |

## pipeline.py

CLI stage orchestration with input, source and artifact integrity checks.

| Function | Contract / implementation role |
|---|---|
| [main](../src/pipeline.py#L16) | Parse CLI arguments, validate run identity and execute requested stage handlers. |

## pose_metrics.py

Similarity-aligned camera comparison; reference units are not assumed to be metres.

| Function | Contract / implementation role |
|---|---|
| [similarity](../src/pose_metrics.py#L6) | Fit target = scale * rotation * source + translation using centered SVD. |
| [compare_poses](../src/pose_metrics.py#L24) | Align common camera centers with Sim(3), then report center and orientation residuals. |
| [center](../src/pose_metrics.py#L29) | Internal helper; see linked implementation for arguments and returned values. |

## prepare.py

Validate images and create calibrated, resized working copies.

| Function | Contract / implementation role |
|---|---|
| [prepare](../src/prepare.py#L8) | Create validated image working copies and a dataset manifest. |

## sfm.py

Invoke COLMAP or import/reuse explicitly identified camera models.

| Function | Contract / implementation role |
|---|---|
| [known_shared_intrinsics](../src/sfm.py#L9) | Load only cameras.txt, never input poses/points, for a shared-camera capture. |
| [sfm](../src/sfm.py#L42) | Select COLMAP execution, verified reuse or explicit model import. |
| [command](../src/sfm.py#L83) | Validate or execute an external command with captured diagnostics. |

## training.py

Replaceable training backend boundary.

| Function | Contract / implementation role |
|---|---|
| [train](../src/training.py#L4) | Execute the explicitly configured backend, validating inputs and exports. |

## visualize.py

Create static projections from real reconstructed points and camera axes.

| Function | Contract / implementation role |
|---|---|
| [visualize](../src/visualize.py#L8) | Export static camera/cloud projections and HTML links. |
| [screen](../src/visualize.py#L17) | Internal helper; see linked implementation for arguments and returned values. |
