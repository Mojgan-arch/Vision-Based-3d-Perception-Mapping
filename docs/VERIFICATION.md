# Preparation verification

Checks performed on 2026-12-12 using the existing Python 3.12.10 environment, without installing dependencies or invoking reconstruction/training.

| Check | Result / scope |
|---|---|
| Existing regression tests | All 14 passed: camera conventions, resizing, text roundtrip, holdout separation, path safety, calibration import, invalid PLY rejection, Sim(3), OpenGL basis |
| Python syntax | All distributed Python files parsed/compiled without writing bytecode |
| Safe imports | All src modules imported without calling trainers or external tools |
| Recorded dependencies | All nine installed package versions match the original lock |
| Historical artifacts | All six stages in each of three runs match original SHA-256 inventories: 18/18 |
| Recorded metrics | Counts, settings, three-target PSNR/SSIM, normalized reprojection and common-camera rotation independently checked from saved data |
| Fixed target bytes | SHA-256 equality confirmed for all three targets across the runs; 640×426 dimensions confirmed |
| Historical source identity | Progressive and high-detail executed-source hashes match the current original source. Baseline differs in brush.py, common.py, prepare.py and sfm.py; retained unchanged and reported |
| Public paths, links, sizes and privacy | See final [audit results](results/publication_audit.json) |
| Original project preservation | Full file size/mtime inventory compared before/after; selected source/evidence SHA-256 checked, original dataset hashes checked; no source writes performed |

The baseline source mismatch is an explicit historical-integrity limitation, not a passing source-equivalence check. No manifest was rewritten to hide it. Destination docstrings also change current hashes. [Copied-file provenance](provenance/copied_files.json) records original and destination hashes separately; [historical checks](results/historical_checks.json) retains the mismatch details.

Tests ran with temporary files directed into ignored `.publication/tmp/` inside the destination. The initial sandbox could not resolve the existing environment's base interpreter; the same environment was used with approved normal-user access. No package installation, system setting change or GPU execution occurred.

`python -B scripts/check_repository.py` repeats static checks. `python -B -m unittest discover -s tests -p "test_*.py" -v` repeats CPU regressions. Real-data verifiers require separately available complete runs; they are not part of unit-test discovery. No clean-machine dependency installation, full pipeline execution, new SfM, Gaussian training, exact optimizer recovery or interactive navigation was tested during preparation.

External attribution/release pages were consulted, but the link check validates local Markdown targets and code-line anchors; it is not an exhaustive external-URL availability test.

## Demonstration-video update — 2026-12-12

The user supplied `assets/pipes_demo.mp4.mp4`. Its SHA-256 remained unchanged. Existing Windows media APIs inspected and transcoded it without installing software: original 4,983,854 bytes, 35.086 seconds, 1130×1080 H.264 at 30 fps; public copy 3,548,767 bytes, approximately 35.100 seconds, 904×864 H.264 at 30 fps with no audio. The public file is below 9,500,000 bytes. A genuine 00:02 frame was extracted to `assets/pipes_demo_thumbnail.jpg`.

All 36 original one-second samples were reviewed for visible private material; the compressed copy was decoded at the same sample times. No visible private paths, personal identifiers or credentials were found in reviewed frames. Original editor metadata includes a unique identifier and an unreviewed AAC track; the public copy omits both, and nonessential descriptive metadata was cleared. Review is sampled, not frame-exhaustive, and original audio was not cleared. ETH3D conditions and recording rights still require publication review.

README links, the thumbnail, MP4 tracks/metadata, source-video preservation, protected-file hashes, public inventory and file-size limits were checked. [Video verification](results/video_verification.json) records the current evidence. The original video, local ZIP backups and `.publication/` are excluded from the publication inventory. Earlier source-project and regression-test results above remain historical evidence; they were not rerun or revalidated against other project directories for this documentation/media update. No original Pipes, Bell or Robotics project was accessed. No SfM/training, Git operation or upload occurred.
