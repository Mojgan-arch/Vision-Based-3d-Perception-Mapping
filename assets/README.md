# Recorded-result gallery

| Asset | Content |
|---|---|
| [Project demonstration](pipes_demo.mp4) | Silent H.264 recording: ETH3D input overview followed by interactive Brush Gaussian model viewing; 35 seconds, 3.55 MB |
| [Demonstration thumbnail](pipes_demo_thumbnail.jpg) | Genuine video frame at approximately 00:02, showing the pipes and Brush model statistics |
| [Architecture](architecture.svg) | Original diagram of the implemented pipeline |
| [Input overview](input_overview.jpg) | Thumbnails of all 14 actual prepared ETH3D Pipes images |
| [Baseline geometry](baseline_geometry.svg) | Actual 924-point reconstruction and 11 camera viewing axes, in three orthographic projections |
| [Progressive geometry](progressive_geometry.svg) | Subsampled visualization of the actual 21,782-point reconstruction and 14 camera axes |
| [Metric chart](metrics.svg) | Verified saved PSNR and SSIM values; zero-origin linear scales |
| [Comparison 1](comparison_1.jpg) | DSC_0634 target and three actual renders |
| [Comparison 2](comparison_2.jpg) | DSC_0640 target and three actual renders |
| [Comparison 3](comparison_3.jpg) | DSC_0645 target and three actual renders |

Comparison columns retain the original ordering: target, baseline, progressive, high-detail (`phase2_improved`). These are JPEG display adaptations of existing report PNGs; metric calculations use the original saved PNG targets/renders, not the compressed display assets. No fabricated reconstruction, synthetic rendering or newly trained model is used.

Geometry figures use each reconstruction's own arbitrary coordinate frame and fit-to-panel scale. They are not aligned overlays or physical-scale comparisons. Amber marks show camera centers and forward viewing axes. Sparse point density is subsampled for lightweight display. The supplied video now documents interactive viewer navigation; see [demonstration details and privacy-review scope](../docs/DEMO.md).

The original `pipes_demo.mp4.mp4` is preserved unchanged locally and ignored for publication. Use the reviewed `pipes_demo.mp4` playback copy. Original audio has not been cleared; the playback copy contains no audio track.

See [attribution and asset-specific terms](ATTRIBUTION.md).
