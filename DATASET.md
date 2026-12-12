# ETH3D Pipes

Source: [ETH3D high-resolution multi-view datasets](https://www.eth3d.net/datasets). Select Pipes and download the DSLR JPG archive separately. The recorded input has 14 images. Configurations expect:

```text
Datasets/ETH3D_Pipes/pipes_dslr_jpg.7z
  pipes/images/dslr_images/*.JPG
  pipes/dslr_calibration_jpg/cameras.txt
  pipes/dslr_calibration_jpg/images.txt
  pipes/dslr_calibration_jpg/points3D.txt
```

Only `cameras.txt` supplies calibration to the fresh COLMAP profiles. Reference poses and points do not seed reconstruction. Reference camera poses support the separate pose evaluation. The laser scan is not used for a geometry-accuracy claim.

The dataset is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), as stated by [ETH3D](https://www.eth3d.net/). Sharing/adaptation requires attribution, indication of changes, noncommercial use and share-alike licensing of adaptations. No endorsement is implied. Confirm that the intended portfolio/publication use meets these conditions before publishing derived imagery.

Credit: Thomas Schöps, Johannes L. Schönberger, Silvano Galliani, Torsten Sattler, Konrad Schindler, Marc Pollefeys and Andreas Geiger, *A Multi-View Stereo Benchmark with High-Resolution Images and Multi-Camera Videos*, CVPR 2017.

No complete dataset is included. Lightweight adaptations are listed individually in [asset attribution](assets/ATTRIBUTION.md). Do not apply a future source-code license to ETH3D data or these adaptations.
