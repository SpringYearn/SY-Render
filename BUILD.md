# Build the SY Render 0.2.6 add-on

Download both source archives and verify them against the [0.2.6 release checksums](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SHA256SUMS.txt). The 0.2.6 source ZIP omits its own checksum file to avoid a circular dependency.

| Archive | Directory to use |
| --- | --- |
| [SOURCE_ONLY_SY_Render_0.2.6.zip](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SOURCE_ONLY_SY_Render_0.2.6.zip) | Set `SY_REPO` to the extracted `SY-Render` directory containing `src`, `tests` and `tools`. |
| [SOURCE_ONLY_SY_Render_0.1.2.zip](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip) | Extract `Blender_SY_Render_1d5ee7b6b8e9.tar.xz` and set `SY_SRC` to the root of that tree. The ZIP also contains dependency sources and the original build documentation. |

The SY tree at `1d5ee7b6b8e931b98620aa7f852ae451ba32818b` already includes the changes from upstream Blender `836beaaf597a4e32fdab207e461c5ce542271db2`. Apply only the cumulative preview patch below.

## Native preview on Windows x64

Use a Visual Studio x64 Developer command prompt with CMake, Git LFS and Ninja on PATH. Set both variables above to absolute paths. Configure the Windows precompiled dependencies at lib/windows_x64 using revision a5426d2cc41dddeaea3dfa150c24798e02f757fc. Instructions and dependency licenses are in the 0.1.2 companion. A release build only needs release libraries. This separate worker includes both Vulkan and OpenGL and omits Cycles. The host can stay on OpenGL while the isolated preview uses Vulkan. Blender's public host and the shipped F12 binary retain their own settings.

~~~bat
cd /d "%SY_SRC%"
git apply --check "%SY_REPO%\src\native\SY-Render-0.2.6-preview.patch"
git apply "%SY_REPO%\src\native\SY-Render-0.2.6-preview.patch"
cmake -S . -B ..\b -G Ninja -C "%SY_REPO%\src\native\preview-options.cmake" -DCMAKE_BUILD_TYPE=Release -DWITH_CYCLES=OFF -DWITH_CYCLES_OSL=OFF -DWITH_LLVM=OFF -DWITH_VULKAN_BACKEND=ON -DWITH_BUILDINFO=OFF -DWITH_UNITY_BUILD=ON -DWITH_COMPILER_PRECOMPILED_HEADERS=ON -DWITH_GTESTS=OFF
cmake --build ..\b --target blender --parallel 8
~~~

Use a clean build directory for the cumulative preview patch. A stale incremental build can miss SY translation units, shader registration and embedded GLSL resources when a localized compiler dependency log is incomplete. Do not stack earlier preview patches.

## Optional Vulkan modules

First build a full add-on without the optional archive. Extract it under a disposable SY_TEST_ROOT/build directory. Set the test environment described below with a fresh, private BLENDER_USER_DATAFILES. Use only the public synthetic fixtures. Set SY_ADDON_KEEP_JOBS=1 and SY_ADDON_STATS=1. Use tests/batch21.ps1 to run new_large_seeds, new_fog_seeds, new_prism_seeds, new_portrait_seeds, new_textured_seeds and new_mixed_seeds on Vulkan (RTX, 1280 × 720 view, SY_TILE=1, SY_SAMPLES=8, SY_DURATION=3). Use the completed SY_Render_*/worker.log files from this run and its private sy_render_core_cache/1d5ee7b6b8e9/sy-vk24 directory. Supply full paths instead of the example names.

~~~bat
cd /d "%SY_REPO%"
python.exe tools\spirv.py "%SY_SRC%\source\blender\draw\engines\sy_render\sy_render_shader.cc" "%CACHE%" ..\sy_static.zip "%LOG1%" "%LOG2%" "%LOG3%" "%LOG4%" "%LOG5%" "%LOG6%"
python.exe tests\cache.py
~~~

Only names matched to SY static shader declarations are accepted. Driver binaries, materials, textures, profiles and other logs stay local. Append --shaders ..\sy_static.zip to the package.py command below to include the modules. They are optional. The preview compiles missing or unmatched modules from its own sources.

## Packaging

For the verified distribution layout, extract the [0.2.5 Windows add-on](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_Render_0.2.5_Blender_4.5_Windows_x64.zip) into `%SY_REPO%\..\previous` after checking its [0.2.5 checksum](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SHA256SUMS.txt). Confirm that `previous\sy_render\PACKAGE.json` and `previous\sy_render\runtime` exist. The packaging tool verifies all 5,446 reused files, including the preserved F12 executable.

Create `%SY_REPO%\..\dist26` and copy the complete `SOURCE_ONLY_SY_Render_0.1.2.zip` there. For all demo checksums, include the three `SY_Demo_*.blend` and three `SY_View_*.png` release files in that directory. Keep the downloaded release checksums separate. The last command writes a fresh `SHA256SUMS.txt` in both `dist26` and `%SY_REPO%`. Run the commands with Python 3.11.

~~~bat
cd /d "%SY_REPO%"
python.exe tools\package.py ..\previous\sy_render ..\previous\sy_render\PACKAGE.json ..\dist26 "%SY_SRC%\..\b\bin\blender.exe"
python.exe tools\source.py ..\dist26
~~~

The extra binary is packaged as runtime/sy_preview.exe, with its own SHA-256 in PACKAGE.json. To build the F12 binary and libraries from source, follow distribution-source/BUILD_FROM_SOURCE.md from the 0.1.2 companion. For a custom runtime, regenerate the original manifest, adjust the packaging fingerprints for the custom build and match the final worker's expected source revision. Compiler, build ID and timestamps can change executable hashes. The prebuilt fingerprints are for release verification.

## Regression tests

Run only with disposable profiles and scenes. Set SY_TEST_ROOT to a test folder with qa21, build/sy_render and tmp inside. Set TEMP and TMP to its tmp folder, BLENDER_USER_CONFIG, BLENDER_USER_DATAFILES, BLENDER_USER_SCRIPTS and BLENDER_USER_EXTENSIONS to private directories under qa21/zip-profile. Set SY_BASELINE to the previous sy_render folder, SY_DIST to dist26. Use tests/install.py with the official Blender background factory profile. See docs/QA_0.2.6_zh-TW.md for timing, interruption and quality checks. Rebuild the embedded GLSL resources after shader edits. The SY_ADDON_PROFILE_GPU diagnostic explicitly waits for GPU completion at each measured boundary. Exclude those runs from FPS results.

For comparable viewport runs, use SY_DURATION=6, SY_SAMPLES=32 and the default window size in tests/batch21.ps1. Prefix the fixture with v025_, package_ or eevee_ for the previous worker, clean ZIP install and official EEVEE. SY_EEVEE_MATCH=1 additionally applies the common ray and shadow options to the comparison scene. The harness never saves those changes to a personal project. Use SY_PHASE_EDITS=1 on fog to verify material edits and topology invalidation. SY_ADDON_PROFILE_BVH=1 and SY_VERIFY_UPLOAD=1 are expensive audits and should be disabled when timing. tests/final.py checks EXR data from the default F12 path. tests/lighting.py separately exercises the optional native response.

For the restart check, first run tests/final.py with SY_SCENE=fire, SY_FINAL=64, SY_SCALE=100 and SY_VARIANTS=base new to generate the reference EXR arrays. Run tests/restart.py and tests/cancel.py using -Startup with the disposable installed profile. Run interrupt.py with a fog scene at SY_TILE=1 so the submission interval is observable. Keep the temporary job retention flag unset during cancellation tests.

## Continuous rotation and startup

Use a new disposable profile for every test series. Prepare an enabled configuration using tests/install.py first, with all four user directories under the test root. For the installed-profile check only, then point BLENDER_USER_SCRIPTS at the scripts folder from the installation. Keep the other three user directories isolated. Pass -Startup to tests/batch21.ps1. Use the official Blender 4.5.5 Python for tests/measure.py. Set OCIO to the official datafiles/colormanagement/config.ocio to include the AgX comparison. The viewport harness counts each displayed pose once.

For the published continuous orbit comparison use -Width 1551 -Height 843 to obtain a 1280 × 720 region on the reference machine. Set SY_EEVEE_MATCH=1, SY_SAMPLES=32, SY_ORBIT_RATE=0.5, SY_DURATION=10 and SY_TILE=8 for large and arena. For fog use SY_DURATION=6 and SY_TILE=1. Use tests/measure.py to count the actual new poses. The viewer's latencies and the EEVEE redraw callback measure different paths. A short run at a small viewport does not predict the cost of a large viewport.

For prism use SY_DURATION=4, SY_ORBIT_RATE=0.12 and SY_TILE=1 so the glass remains visible at the final pose. Compare SY_PREVIEW_DEVICE=VULKAN and OPENGL at both 1 and 32 samples with the same build. Set OCIO to Blender's datafiles/colormanagement/config.ocio and call display_error in tests/measure.py for warm and settle. To isolate the sampling sequence set SY_ADDON_LEGACY_SAMPLING=1 in the disposable worker environment. To isolate the one-pixel volume store path use SY_RENDER_FULL_PREFIX=1. Unset these diagnostics before timing.

For single-sample, fixed-pose regression tests, use SY_ORBIT_START=0, SY_ORBIT_RATE=0.12, SY_DURATION=4, SY_SAMPLES=1 and SY_ORBIT_STEPS=8. Use the prism fixture once per version and device. Match the saved capture_pose matrices across all four logs. Compare warm, step1 through step7 and settle with display_error. Repeat at SY_ORBIT_STEPS=20 on 0.2.6 to exercise both memory and entry-count eviction. The 0.2.5 OpenGL worker previously stopped at the first eviction. Lockstep logs have no FPS. Leave SY_ORBIT_STEPS unset for all continuous rotation tests. For the reverse arc use SY_ORBIT_START=0.48, SY_ORBIT_RATE=-0.24 and SY_DURATION=2. To switch between separate test extractions, SY_ZIP_PROFILE is the directory name under qa21 (defaults to zip-profile).

For the odd-size edit test, set SY_TILE=1, SY_PHASE_EDITS=1 and SY_DURATION=3 on package_fog_edit with -Width 1043 -Height 603. Repeat with SY_ORTHO=1 and SY_ORTHO_CLIP=24. With default orthographic clip distance the full world fog attenuates the edit below this fixture's detection threshold. The QA report records the failed case as well.

To measure startup without disturbing other applications, point BLENDER_USER_DATAFILES at a new empty directory per run. Compare the distributed add-on with a second test extraction omitting only its optional sy_static.zip. Keep the same worker, device and shader cache policy. SY_PREVIEW_STARTUP reports the time through first frame receipt and the static shader stage separately. The driver and OS can still retain their own caches.

## 0.2.6 validation

Keep the reference directory pointed at a separate, complete 0.2.5 installation. Test the release ZIP from a disposable profile. Run tests/transport.py with the bundled Python to check ownership and reject a generation change during the copy. No settings changes are required in a normal install.

- Run fog and arena with SY_TILE=1, SY_DURATION=6, then large with SY_TILE=8 and SY_DURATION=10. Use SY_SAMPLES=32 and SY_EEVEE_MATCH=1. Alternate v025_ and package_ first in each pair. Capture three rounds and a separate eevee_ run. Use tests/measure.py for FPS, POST_PIXEL spacing, AgX errors, convergence and the per-stage clock deltas. The readback interval includes waiting for previous GPU work.
- For exact pose matching, run each of prism, fog, arena and large using SY_ORBIT_STEPS=8, SY_SAMPLES=1, SY_DURATION=4, SY_ORBIT_START=0 and SY_ORBIT_RATE=0.12. Run the reverse test from 0.48 with rate -0.12. With OCIO configured as above run python tests/orbit_compare.py <qa21> v025_arena_walk package_arena_walk. No throughput estimate is made from these runs.
- Diagnostic switches for separate runs include SY_ADDON_STATS=1 and SY_ADDON_AUDIT_NORMALS=1 for the full per-triangle packed normal, material, light link and UV address checks. Try mixed and textured as well as large. SY_ADDON_FULL_NORMALS=1 keeps literal FP32 normals. SY_ADDON_SEPARATE_BATCHES=1 rebuilds draw batch lookups per object. SY_ADDON_OWNED_UPLOAD=1 allocates fresh host copies for late images.
- SY_ADDON_025_WINDOW=1 restores the original coarser emission bins. Use SY_ADDON_FULL_EXTINCTION=1 to disable only the constant suffix. SY_ADDON_WINDOW_RETRY=1 deliberately predicts a single emission cell. SY_ADDON_FORCE_BORDER=1 forces a fallback even when occupancy would pass the border check. Use these only with synthetic fixtures and enough VRAM to fit the reference.
- A static view can have small run-to-run variations. Compare the same backend and same sample count to a pair of independent baseline runs. Report image errors and keep alpha, invalid values and F12 channels in separate checks. Remove all optional variables before benchmarking.
