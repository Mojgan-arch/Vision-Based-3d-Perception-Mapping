# Evaluation

Exact recorded values and per-image measurements are preserved in [comparison.json](results/comparison.json); source-report SHA-256 values appear in [evidence.json](provenance/evidence.json). Absolute run roots were removed from the public comparison export. Historical executed-source hash lists remain unchanged under `provenance/`.

## Image metrics

`src.evaluate.image_metrics` converts equal-sized saved RGB arrays to [0,1]. MSE is the mean squared channel/pixel difference; PSNR is `10 log10(1/MSE)` dB. A perfect match is represented by `perfect_match=true` and a null PSNR rather than non-finite JSON. Reported run PSNR is the arithmetic mean of three per-view PSNR values, not PSNR from pooled MSE.

SSIM uses scikit-image with `data_range=1`, `channel_axis=2`, Gaussian weights, sigma 1.5 and population covariance. Brush internal SSIM can differ due to implementation conventions. Both metrics are recomputed from actual saved renders and fixed target images; no training is needed for this check.

## Reprojection

`src.evaluate.reprojection` compares observed pixels with pinhole projections of their associated sparse points, excludes invalid point IDs and counts observations behind the camera. It reports mean and RMS Euclidean residuals in working pixels. `scripts/compare_runs.py:normalized_reprojection` scales each residual by `1600/max(width,height)` before averaging. Thus 0.2042976335 is a pixel error at a standardized 1600-pixel long edge, not a dimensionless metric. Native mean residuals are 0.4259359597 (baseline) and 0.4085952671 (later SfM).

## Pose comparison

`src.pose_metrics.similarity` fits a least-squares Sim(3) transformation to common camera centers using centered SVD, a reflection correction, scale and translation. `compare_poses` reports residual centers and relative rotation angles from the rotation-matrix trace. Alignments are fitted to the evaluated cameras, not an independent alignment subset.

On the identical 11 baseline cameras, mean rotation error changes from 0.3969472713° to 0.0381315900°, and center RMSE relative to the reference camera bounding-box diagonal changes from 0.2669177016% to 0.0484458492%. For all 14 later cameras, mean rotation error is 0.0444161100°; do not substitute that value for the 11-camera comparison. Reference coordinate units have not been independently certified as metres.

## Interpretation and boundaries

Both later models improve SSIM and show sharper detail, but reduce mean PSNR. The 960-pixel run outperforms the longer 1280-pixel run on both held-out metrics. Registration, appearance and physical geometry are different questions. No reference-scan geometric accuracy/completeness result is claimed, and no model is described as a validated surface.

Historical integrity checks compare artifacts with their original manifests. Current documentation additions change current-source hashes; these must never replace executed-source hashes. `tests/verify_reconstruction.py` remains unchanged and is intended for compatible fresh, non-reused COLMAP/Brush runs. It is not a suitable historical-current-source equivalence test or reused-SfM verifier. `scripts/compare_runs.py` additionally expects an authentic `baseline_snapshot.json` in its output directory and logs relative to the working directory. Neither script is run automatically by unit-test discovery.

See [verification scope and outcomes](VERIFICATION.md) for what was actually checked during preparation.

## Comparing newly reproduced runs

After completing your own baseline, and before later experiments, record its preservation snapshot with the new portable helper below. It checks existing stage manifests and refuses to overwrite an existing snapshot. Do not use it to replace a lost historical snapshot or repair a failed historical check.

```powershell
.\.venv\Scripts\python.exe -B scripts/snapshot_baseline.py --baseline outputs/ETH3D_Pipes/colmap_brush_calibrated --logs logs/ETH3D_Pipes/colmap_brush_calibrated --out outputs/phase2/baseline_snapshot.json
```

After your progressive/high-detail runs finish, execute the original comparison script from the repository root:

```powershell
.\.venv\Scripts\python.exe -B scripts/compare_runs.py --baseline outputs/ETH3D_Pipes/colmap_brush_calibrated --runs outputs/ETH3D_Pipes/phase2_progressive outputs/ETH3D_Pipes/phase2_improved --out outputs/phase2
```

This verifies saved artifacts and original inputs, recomputes metrics and writes a new comparison outside run stages. It does not reconstruct or train. Its generated reports contain resolved local paths; sanitize a separate copy before sharing. Neither of these commands was used to rewrite the original historical comparison during publication preparation.
