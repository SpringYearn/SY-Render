# Build the SY Render 0.2.4 add-on

Obtain both SOURCE_ONLY_SY_Render_0.2.4.zip and [SOURCE_ONLY_SY_Render_0.1.2.zip](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip). Check SHA256SUMS.txt from the 0.2.4 release assets. The source ZIP omits its own checksum file to avoid a circular dependency. The latter archive includes the complete SY Blender tree, corresponding dependency sources and the original build documentation. The upstream Blender baseline is 836beaaf597a4e32fdab207e461c5ce542271db2. Start the preview build from the SY 1d5ee7b6b8e931b98620aa7f852ae451ba32818b tree in Blender_SY_Render_1d5ee7b6b8e9.tar.xz. Do not apply the older Blender-to-SY patch a second time.

## Native preview on Windows x64

Use a Visual Studio x64 Developer command prompt with CMake, Git LFS and Ninja on PATH. Set SY_REPO to this repository and SY_SRC to the extracted SY tree, then change to SY_SRC. Configure the Windows precompiled dependencies at lib/windows_x64 using revision a5426d2cc41dddeaea3dfa150c24798e02f757fc. Instructions and dependency licenses are in the 0.1.2 companion. A release build only needs release libraries. This separate worker includes both Vulkan and OpenGL and omits Cycles. The host can stay on OpenGL while the isolated preview uses Vulkan. Blender's public host and the shipped F12 binary retain their own settings.

~~~bat
cd /d "%SY_SRC%"
git apply --check "%SY_REPO%\src\native\SY-Render-0.2.4-preview.patch"
git apply "%SY_REPO%\src\native\SY-Render-0.2.4-preview.patch"
cmake -S . -B ..\b -G Ninja -C "%SY_REPO%\src\native\preview-options.cmake" -DCMAKE_BUILD_TYPE=Release -DWITH_CYCLES=OFF -DWITH_CYCLES_OSL=OFF -DWITH_LLVM=OFF -DWITH_VULKAN_BACKEND=ON -DWITH_BUILDINFO=OFF -DWITH_UNITY_BUILD=ON -DWITH_COMPILER_PRECOMPILED_HEADERS=ON -DWITH_GTESTS=OFF
cmake --build ..\b --target blender --parallel 8
~~~

Use a clean build directory for the cumulative preview patch. A stale incremental build can miss SY translation units, shader registration and embedded GLSL resources when a localized compiler dependency log is incomplete. Do not stack earlier preview patches.

## Optional Vulkan modules

First build a full add-on without the optional archive. Extract it under a disposable SY_TEST_ROOT/build directory. Set the test environment described below with a fresh, private BLENDER_USER_DATAFILES. Use only the public synthetic fixtures. Set SY_ADDON_KEEP_JOBS=1 and SY_ADDON_STATS=1. Run tests/batch21.ps1 on the new_fog_seed, new_large_seed, new_glass_seed, new_portrait_seed and new_prism_seed cases on an NVIDIA Vulkan system. Repeat fog and glass with SY_ADDON_SOFTWARE_TREE=1. Use the completed SY_Render_*/worker.log files from this run and its private sy_render_core_cache/1d5ee7b6b8e9/sy-vk24 directory. Supply full paths instead of the example names.

~~~bat
python.exe tools\spirv.py "%SY_SRC%\source\blender\draw\engines\sy_render\sy_render_shader.cc" "%CACHE%" ..\sy_static.zip "%LOG1%" "%LOG2%" "%LOG3%" "%LOG4%" "%LOG5%" "%LOG6%" "%LOG7%"
python.exe tests\cache.py
~~~

Only names matched to SY static shader declarations are accepted. Driver binaries, materials, textures, profiles and other logs stay local. Append --shaders ..\sy_static.zip to the package.py command below to include the modules. They are optional. The preview compiles missing or unmatched modules from its own sources.

## Packaging

For the verified distribution layout, extract a clean previous official SY add-on 0.2.3 into a staging directory called previous. Its runtime and PACKAGE.json supply the unchanged 5,446 runtime files shared by both workers. The packaging tool verifies every reused file including the preserved F12 executable. For all demo checksums include the three release SY_Demo_*.blend and SY_View_*.png examples alongside the two archives. Copy the complete SOURCE_ONLY_SY_Render_0.1.2.zip into dist24. Run from SY_REPO with Python 3.11. Adjust paths to the staging directories if necessary.

~~~bat
python.exe tools\package.py ..\previous\sy_render ..\previous\sy_render\PACKAGE.json ..\dist24 "%SY_SRC%\..\b\bin\blender.exe"
python.exe tools\source.py ..\dist24
~~~

The extra binary is packaged as runtime/sy_preview.exe, with its own SHA-256 in PACKAGE.json. To build the F12 binary and libraries from source, follow distribution-source/BUILD_FROM_SOURCE.md from the 0.1.2 companion. For a custom runtime, regenerate the original manifest, adjust the packaging fingerprints for the custom build and match the final worker's expected source revision. Compiler, build ID and timestamps can change executable hashes. The prebuilt fingerprints are for release verification.

## Regression tests

Run only with disposable profiles and scenes. Set SY_TEST_ROOT to a test folder with qa21, build/sy_render and tmp inside. Set TEMP and TMP to its tmp folder, BLENDER_USER_CONFIG, BLENDER_USER_DATAFILES, BLENDER_USER_SCRIPTS and BLENDER_USER_EXTENSIONS to private directories under qa21/zip-profile. Set SY_BASELINE to the previous sy_render folder, SY_DIST to dist24. Use tests/install.py with the official Blender background factory profile. See docs/QA_0.2.4_zh-TW.md for timing, interruption and quality checks. Rebuild the embedded GLSL resources after shader edits. The SY_ADDON_PROFILE_GPU diagnostic explicitly waits for GPU completion at each measured boundary. Exclude those runs from FPS results.

For comparable viewport runs, use SY_DURATION=6, SY_SAMPLES=32 and the default window size in tests/batch21.ps1. Prefix the fixture with v023_, package_ or eevee_ for the previous worker, clean ZIP install and official EEVEE. SY_EEVEE_MATCH=1 additionally applies the common ray and shadow options to the comparison scene. The harness never saves those changes to a personal project. Use SY_PHASE_EDITS=1 on fog to verify material edits and topology invalidation. SY_ADDON_PROFILE_BVH=1 and SY_VERIFY_UPLOAD=1 are expensive audits and should be disabled when timing. tests/final.py checks EXR data from the default F12 path. tests/lighting.py separately exercises the optional native response.

For the restart check, first run tests/final.py with SY_SCENE=fire, SY_FINAL=64, SY_SCALE=100 and SY_VARIANTS=base new to generate the reference EXR arrays. Run tests/restart.py and tests/cancel.py using -Startup with the disposable installed profile. Run interrupt.py with a fog scene at SY_TILE=1 so the submission interval is observable. Keep the temporary job retention flag unset during cancellation tests.

## Continuous rotation and startup

Use a new disposable profile for every test series. Prepare an enabled configuration using tests/install.py first, with all four user directories under the test root. For the installed-profile check only, then point BLENDER_USER_SCRIPTS at the scripts folder from the installation. Keep the other three user directories isolated. Pass -Startup to tests/batch21.ps1. Use the official Blender 4.5.5 Python for tests/measure.py. Set OCIO to the official datafiles/colormanagement/config.ocio to include the AgX comparison. The viewport harness counts each displayed pose once.

For the combined scene use SY_DURATION=60 and the labels v023_arena_sustain24, package_arena_sustain24 and eevee_arena_sustain24. Repeat with SY_LIGHT_FINISH=1 on package_arena_sustainfx24. For dense volumes use the fog fixture and SY_TILE=1. These variables change only synthetic test scenes. A short run on a small viewport does not predict the cost of a large viewport.

To measure startup without disturbing other applications, point BLENDER_USER_DATAFILES at a new empty directory per run. Compare the distributed add-on with a second test extraction omitting only its optional sy_static.zip. Keep the same worker, device and shader cache policy. SY_PREVIEW_STARTUP reports the time through first frame receipt and the static shader stage separately. The driver and OS can still retain their own caches.
