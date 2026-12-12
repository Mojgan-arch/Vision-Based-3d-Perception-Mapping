# Experimental methodology

The baseline uses 1600-pixel-long-edge working images, shared supplied calibration and fresh COLMAP poses. The progressive profile increases the working edge to 3200 pixels, uses quality-98 JPEG preparation without chroma subsampling, more SIFT features, guided exhaustive matching, additional registration attempts, two-view tracks and final bundle adjustment. Intrinsics remain fixed. The high-detail profile reuses progressive SfM and trains a separate Gaussian model.

## Geometry

COLMAP image quaternions have scalar-first order `(w,x,y,z)`. `model.rotation` normalizes them and returns R. World-to-camera coordinates are `x_c = R X_w + t`; the optical center is `C = -Rᵀt`. The pinhole matrix contains `(fx, fy, cx, cy)` and projects `u = fx*x/z + cx`, `v = fy*y/z + cy`. Resizing scales horizontal and vertical focal lengths/principal points separately, including rounding effects. Shared-calibration import reads only cameras.txt, never reference poses or points.

SIFT detects/describes local image structure. Matching establishes tentative correspondences, with geometric verification performed inside COLMAP. Triangulation estimates 3D points from corresponding rays; bundle adjustment jointly refines estimated camera extrinsics and points to reduce projection residuals, while the supplied intrinsics are fixed for these profiles. Python configures and validates these external operations.

For Brush's NeRF/OpenGL transforms, `fixed_evaluation.frame` computes `inverse([R|t]) @ diag(1,-1,-1,1)`. This converts world-to-camera OpenCV-style axes into camera-to-world axes with +Y up and -Z forward. The regression suite checks that convention.

## Gaussian representation and optimization

A Gaussian has a 3D mean, anisotropic covariance (scale and rotation), opacity and appearance coefficients. Spherical harmonics model view-dependent color; degree L has `(L+1)^2` coefficients per color channel. Recorded degrees are 0, 2 and 3. Brush controls optimization, densification, pruning and rasterization. Python supplies calibrated views, sparse initialization and bounded configuration settings; these bounds do not guarantee a precise GPU allocation ceiling.

## Fixed-target protocol

The baseline registers 11 images, splits 8 training/3 holdout views, and trains 1,500 steps at 640 pixels. The two later runs register 14 and use 11 training/3 holdout views. The exact target identities are DSC_0634.JPG, DSC_0640.JPG and DSC_0645.JPG. Later runs retain the baseline target PNG bytes, dimensions (640×426) and pixel intrinsics, using their own estimated extrinsics. Training resolutions are 960/1280 pixels with 5,000/15,000 steps.

All images can influence SfM poses, triangulation and initial colors. The holdout restriction applies only to Gaussian optimization. Multiple factors change simultaneously, so results are neither a controlled ablation nor evidence of general performance on other scenes. PLY recovery is a warm start with optimizer reinitialization, not exact optimization continuation.
