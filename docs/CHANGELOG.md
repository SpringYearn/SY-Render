# 0.2.0 preview

Based on v0.1.2 at f48e57e. The bundled Blender 4.5.5 SY core is unchanged.

- Replaced repeated viewport scene export and per-pose EXR/PNG jobs with a persistent per-view worker in an isolated OpenGL session. No network service is required.
- Added versioned latest-value command and reply buffers, double-buffered scene-linear float images, per-viewport request IDs and copy validation. The worker uses a parent process handle and releases offscreen resources on exit.
- Added native progressive checkpoints, adaptive sample targets and independent viewport and F12 settings. Each checkpoint renders its own samples. No temporal accumulation across poses.
- Added transform, common light and unlinked Principled updates, animation evaluation, OpenVDB sequence path checks and full resynchronization for unsupported changes.
- Added normal Blender playback and SY forward or backward review with frame acknowledgement. The host displays frame number, sample count and target. Added Traditional and Simplified Chinese UI and tooltip translations.
- Added stationary camera DOF with the real focus and aperture settings in a temporary camera. While moving, the offscreen pass uses the viewport matrices.
- Retained the original full F12 exporter and EXR return path. Disabled unnecessary host GPU ownership during the wait. Isolated temporary profiles, checked cancellation and cleaned stopped preview workers.
- Added disposable-profile installation and restart checks, rendering and animation regression tests, performance measurements, GPL companion verification and package scripts.

See QA_0.2.0_zh-TW.md for limitations, including host Escape testing and the remaining performance gap.
