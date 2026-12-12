# Project demonstration

The supplied recording shows the ETH3D Pipes input-image overview at approximately 0–2 seconds, followed by interactive exploration of the Gaussian model in Brush through the end. Visible model statistics show 200,000 splats and SH degree 2, consistent with the progressive experiment; a run-directory identity is not visible, so the video alone does not establish exact run provenance. Rendering artifacts remain visible, especially during wider viewpoints. This is a recording of a reconstructed scene, not new SfM/training or a robotics localization demonstration.

## Files and encoding

| File | Role | Bytes | Decimal MB | Duration | Resolution | Encoding |
|---|---|---:|---:|---:|---|---|
| `assets/pipes_demo.mp4.mp4` | Supplied original, preserved locally and excluded from publication inventory | 4,983,854 | 4.984 | 35.086 s | 1130×1080, 30 fps | H.264 |
| [assets/pipes_demo.mp4](../assets/pipes_demo.mp4) | Compressed public playback copy | 3,548,767 | 3.549 | 35.100 s | 904×864, 30 fps | H.264, no audio track |
| [assets/pipes_demo_thumbnail.jpg](../assets/pipes_demo_thumbnail.jpg) | Actual frame at approximately 00:02 | See [media audit](results/video_verification.json) | — | — | 1130×1080 | JPEG |

The original filename has a duplicated `.mp4` extension. It was neither renamed nor overwritten. Its SHA-256 is `31abce45d04d67ff0020dcd04f3786e17b593ea00872a4302fc8e720c717c02f` and was checked again after processing.

Processing used the existing Windows Media Foundation/WinRT media APIs. No FFmpeg executable was found on PATH or in the available runtime, and no software was installed. The playback copy preserves the full sequence and aspect ratio, uses an 800 kbit/s target video bitrate, and omits audio. The approximately 14 ms duration difference is frame/container timing rounding, not a content trim. The 3,548,767-byte file is below the requested 9,500,000-byte limit. No scenes or reconstruction details were synthesized.

## Privacy and publication review

Frames were extracted at every integer second from 0 through 35; all 36 original samples were visually reviewed, with enlarged inspection of the image overview and Brush interface. Sampled compressed frames were decoded across the same timeline to check the output. This is a sampled review, not a guarantee about every intervening frame.

No visible personal names, account names, email addresses, private filesystem paths, credentials, confidential documents or identifiable people were found in the reviewed samples. The recording contains ETH3D image filenames, the Brush application interface, model statistics and GPU model/driver information. The scene itself contains ordinary facility signage. No additional private project content was identified. File Explorer owner/computer/path properties describe the local filesystem and are not themselves video-frame content.

The original contains an AAC audio track, which was not listened to or cleared for publication. The distributed playback copy has **no audio track**, avoiding unreviewed speech/music. The original remains local and excluded; publishing it separately requires an audio review. The original container also contains editor settings and a unique editor video identifier; these were not carried into the public copy. Nonessential descriptive metadata in the playback copy was cleared. Findings and track details are in [video_verification.json](results/video_verification.json).

ETH3D credit and CC BY-NC-SA 4.0 conditions remain in [asset attribution](../assets/ATTRIBUTION.md). Confirm the intended publication satisfies the noncommercial/share-alike conditions and that you have rights to publish the recording. Project source ownership/license approval is still unresolved as documented in [publication eligibility](PUBLICATION_ELIGIBILITY.md). The recording does not establish validated physical geometry, live robot perception or a performance benchmark.

## GitHub inline player — pending an authorized upload

The README currently uses a clickable thumbnail linked to the repository-relative MP4. This is a portable file link, not a promise of an inline player on every Markdown renderer.

After explicit publication approval and repository creation:

1. Attach the reviewed `assets/pipes_demo.mp4` using GitHub's supported Markdown attachment interface. This uploads immediately, so do not do this before approval.
2. Copy the actual URL returned by GitHub into the `GITHUB_HOSTED_DEMO` comment location in README.md, on its own paragraph. Do not invent a URL or substitute a guessed raw repository URL.
3. Check GitHub Preview for inline playback, preserve the thumbnail fallback and retain ETH3D attribution.

GitHub recommends H.264 for compatibility and documents its attachment behavior and size limits in [Attaching files](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files). No URL was fabricated, no attachment was uploaded and no remote repository was created during this work.
