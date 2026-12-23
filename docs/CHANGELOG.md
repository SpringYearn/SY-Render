# 0.2.6 preview

2026-12-23. Official Blender 4.5 add-on for Windows x64.

- Store uniform extinction suffixes once per column in eligible Vulkan tile 1 previews. Keep full-resolution volume lighting, jitter, shadow samples and the source grid. Validate local occupancy and emission on the GPU and replay from full storage on any miss.
- Use tighter emission allocations and reuse the extinction storage after scattering for the visible transmittance prefixes.
- Deduplicate exact FP32 normals in large hardware query scenes when the indexed layout shrinks storage. Keep optional UV records, object IDs, individual light links and original hit order. Reuse identical single-material mesh batch requests within one sync.
- Skip overwritten reflection work on single-closure Vulkan transmission except Burley subsurface. Avoid stale camera work and reuse a CPU upload buffer only for transient frames. Expose stage timestamps to the test harness.
- Keep the separate F12 settings and the original final renderer. Include a refreshed set of 88 static Vulkan shader modules, reproducible tests and GPL source links.

# 0.2.5 preview

2026-12-23. Official Blender 4.5 add-on for Windows x64.

- At volume tile size 1, limit in-place Vulkan preview writes to the prefixes used by the depth resolve. Preserve the full shadow extinction data, jitter, transport integration and guard samples. Keep the existing path for forward surfaces.
- Avoid redundant world-only volume grid sampling, duplicate shadow tile requests and consecutive identical mesh/material lookups. Pair independent shadow fetches while preserving hit evaluation order.
- In refractive previews, index the secondary light sequence by integer receiver coordinates to reduce cross-backend variation at high-contrast edges. The default F12 worker stays unchanged.
- Fix the LRU image accounting when an old pose leaves the cache. Test repeated eviction at the existing 128 MiB or 16-view limits and on both actual preview backends.
- Add short-arc prism comparisons and a 0.2.4 baseline to the viewport tests. See [the benchmark report](QA_0.2.5_zh-TW.md) for limitations and remaining differences.

# 0.2.4 preview

2026-12-23. Official Blender 4.5 add-on for Windows x64.

- Use isolated Vulkan previews automatically on NVIDIA RTX. Accelerate world queries with hardware AABB candidates and retain SY intersection rules. Keep the complete software hierarchy and OpenGL fallback.
- Reuse repeated mesh data and store full-precision UVs only for triangles using textures. Compact world-hit work and transfer the original RGBA16F values directly when supported.
- Reduce volume storage with constant-world reuse, guarded phase handling and bounded local emission storage with a full-grid retry. Update supported numeric world and VDB material edits without restarting the preview.
- Ship optional validated SPIR-V modules and defer unused pipeline specializations. Keep separate caches and full binary verification.
- Add an opt-in lighting response for rough reflections, penumbra, volume rims and dispersion. The four controls default to zero. Preserve the previous final worker when all four are off.
- Include a new Nocturne scene, translated options, diagnostics, validation scripts and release measurements.

# 0.2.3 preview

2026-12-23. Built on 0.2.2. Windows x64, Blender 4.5, OpenGL.

- Skip unused offscreen shader warm-ups and defer optional ray tracing passes until needed. Share repeated lighting work in the SY shaders.
- Separate triangle intersection data from shading data. Refit the SY world hierarchy using raw bounds, then pad once. Build the ordered upload directly to reduce transient allocations.
- Avoid a redundant scene update when only the preview sample count changes. Reset accumulation and temporal history on refinement. Keep the camera depth of field and F12 paths intact.
- Add paired fog and large scene measurements, ray hit checks and a volume tile size 1 test. See [the test report](QA_0.2.3_zh-TW.md).

# 0.2.2 preview

2026-12-23. Built on 0.2.1. Windows x64, Blender 4.5, OpenGL.

- Use a dedicated SY offscreen process for interactive draws. Keep the F12 executable, libraries, final worker, settings and scene export contract from v0.2.1.
- Dispatch screen and fallback rays with the existing uniform bin and refraction flag. Start world shader compilation early. Record scene, shader, draw and readback timings locally.
- Cancel stale refinements between native samples. Never label a cancelled batch as final or cache it. Camera DOF via the final-render operator still runs as a batch.
- Preserve full floating point bounds and triangle order in 32-byte GPU nodes. Use parallel slab evaluation on regular rays, retain zero-axis handling and move centroid work out of the refit path. Specialize the production volume light list separately from diagnostic branches.
- Keep old control page sizes readable for reporting a required restart after an on-disk upgrade. Existing sessions should still be closed before updating.
- See docs/QA_0.2.2_zh-TW.md for the measured trade-offs, test configuration and open limitations.

# 0.2.1 preview

2026-12-19. Based on the 0.2.0 interactive add-on at c1a46b2. The runtime, native source patch, final worker and shipped lighting algorithms are unchanged.

- Coalesce dependency graph invalidations. Let the first draw finish and identify stale content during a same-frame snapshot replacement. Force refresh remains available. Track simple World Background color and strength directly.
- Report worker phase and elapsed time in English, Traditional Chinese and Simplified Chinese. Explain the empty-view-layer case and preserve a short sanitized diagnostic on an exception.
- Avoid repeated object invalidation on motion in the isolated worker. For expensive native passes, skip redundant intermediate batches and refine straight to the selected full sample count. Restore normal updates for a settled draw.
- Cache exact matching views in a bounded in-memory store per viewport. Invalidate on scene deltas, frame and configuration changes. No motion warping or image downscaling.
- Add regression tests for graph storms, exact revisits, camera DOF, large scenes, volumes and paired 64-sample results. Include two original samples and the measured limits in the release folder.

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
