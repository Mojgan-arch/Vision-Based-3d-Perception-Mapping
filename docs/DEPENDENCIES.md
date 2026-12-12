# Dependencies

The source `logs/provision/environment.json` records Python 3.12.10, COLMAP 4.2.1 CPU Windows and Brush 0.3.0. These are historical environment facts. The original source tool lock includes exact archive sizes and SHA-256 values; the destination retains those values and removes only the private interpreter path.

Direct Python requirements are NumPy 2.2.6, Pillow 11.3.0 and scikit-image 0.25.2. The recorded lock also pins ImageIO 2.38.2, lazy-loader 0.6, networkx 3.7, packaging 26.4, SciPy 1.18.1 and tifffile 2026.11.26. These unusually recent version strings are preserved from the actual source lock, not substituted with guessed versions. [Installed metadata](results/dependency_metadata.json) records the environment used for local checks. A clean-environment installation was not attempted.

Official sources: [Python](https://www.python.org/downloads/), [COLMAP installation](https://colmap.github.io/install.html), [COLMAP release](https://github.com/colmap/colmap/releases/tag/4.2.1), [Brush release](https://github.com/ArthurBrussee/brush/releases/tag/v0.3.0). Python packages are installed by the user from the lock file after approving installation. No provisioning script is included: the historical script embeds machine-specific interpreter/download workflow assumptions.

The existing Vulkan-capable driver is used by Brush; no driver or global environment change is prescribed. `Context.command` launches subprocesses and samples `nvidia-smi` if available. Missing sampling does not create a hard memory guarantee. Windows bsdtar supplies archive listing/extraction. Optional gsplat dependencies are deliberately outside the supported requirements.
