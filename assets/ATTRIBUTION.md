# Asset attribution and transformation record

ETH3D Pipes data: Thomas Schöps, Johannes L. Schönberger, Silvano Galliani, Torsten Sattler, Konrad Schindler, Marc Pollefeys and Andreas Geiger. *A Multi-View Stereo Benchmark with High-Resolution Images and Multi-Camera Videos*, CVPR 2017. [Original dataset and terms](https://www.eth3d.net/), [dataset downloads](https://www.eth3d.net/datasets), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

The following ETH3D-derived adaptations retain **CC BY-NC-SA 4.0** conditions. Their inclusion does not relicense project source code. Attribution does not imply endorsement. Confirm the intended public use is noncommercial; do not strip these notices when sharing.

| Files | Source-relative evidence | Changes |
|---|---|---|
| pipes_demo.mp4 | User-supplied assets/pipes_demo.mp4.mp4 | Complete recorded sequence transcoded locally to 904×864 H.264 at 30 fps; audio omitted; ETH3D input images and reconstructed model shown in Brush |
| pipes_demo_thumbnail.jpg | User-supplied assets/pipes_demo.mp4.mp4, approximately 00:02 | Actual decoded video frame exported as JPEG; no synthetic image content |
| input_overview.jpg | outputs/ETH3D_Pipes/phase2_progressive/prepare/images | 14 real prepared images reduced to thumbnails, labeled and arranged in a contact sheet; metadata omitted |
| comparison_1.jpg, comparison_2.jpg, comparison_3.jpg | outputs/phase2/comparison_1.png through comparison_3.png | Existing target/render panels encoded as JPEG at quality 88; metadata omitted; original column captions retained |
| baseline_geometry.svg | outputs/ETH3D_Pipes/colmap_brush_calibrated/sfm/scene.json | Recorded points/cameras projected in XY/XZ/YZ; labels/styles added |
| progressive_geometry.svg | outputs/ETH3D_Pipes/phase2_progressive/sfm/scene.json | Recorded points subsampled and projected in XY/XZ/YZ; camera axes and labels added |

`architecture.svg` is an original explanatory diagram. `metrics.svg` is a new plot of verified numeric results from the saved comparison report. No project-wide license is assigned to these original authored materials pending the owner's decision. Source/destination hashes for prepared assets appear in [the asset manifest](../docs/provenance/assets.json).

The demonstration and thumbnail are ETH3D-derived visual adaptations and retain the same CC BY-NC-SA 4.0 conditions described above. Brush is credited as the viewer/renderer; its interface is visible in the recording, but no executable is distributed. The original recording is retained unchanged for provenance and excluded from the public inventory. Confirm recording rights and intended noncommercial use before publication; audio in the original was not reviewed and is absent from the public copy.
