# Build the SY Render 0.2.3 add-on

Obtain both SOURCE_ONLY_SY_Render_0.2.3.zip and [SOURCE_ONLY_SY_Render_0.1.2.zip](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip). Check SHA256SUMS.txt from the 0.2.3 release assets. The source ZIP omits its own checksum file to avoid a circular dependency. The latter archive includes the complete SY Blender tree, corresponding dependency sources and the original build documentation. The upstream Blender baseline is 836beaaf597a4e32fdab207e461c5ce542271db2. Start the preview build from the SY 1d5ee7b6b8e931b98620aa7f852ae451ba32818b tree in Blender_SY_Render_1d5ee7b6b8e9.tar.xz. Do not apply the older Blender-to-SY patch a second time.

## Native preview on Windows x64

Use a Visual Studio x64 Developer command prompt with CMake, Git LFS and Ninja on PATH. Set SY_REPO to this repository and SY_SRC to the extracted SY tree, then change to SY_SRC. Configure the Windows precompiled dependencies at lib/windows_x64 using revision a5426d2cc41dddeaea3dfa150c24798e02f757fc. Instructions and dependency licenses are in the 0.1.2 companion. A release build only needs release libraries. This is a separate offscreen OpenGL worker, so its build omits Cycles and Vulkan. Blender's public host and the shipped F12 binary retain their own settings.

~~~bat
cd /d "%SY_SRC%"
git apply --check "%SY_REPO%\src\native\SY-Render-0.2.3-preview.patch"
git apply "%SY_REPO%\src\native\SY-Render-0.2.3-preview.patch"
cmake -S . -B ..\b -G Ninja -C "%SY_REPO%\src\native\preview-options.cmake" -DCMAKE_BUILD_TYPE=Release -DWITH_CYCLES=OFF -DWITH_CYCLES_OSL=OFF -DWITH_LLVM=OFF -DWITH_VULKAN_BACKEND=OFF -DWITH_BUILDINFO=OFF -DWITH_UNITY_BUILD=ON -DWITH_COMPILER_PRECOMPILED_HEADERS=ON -DWITH_GTESTS=OFF
cmake --build ..\b --target blender --parallel 8
~~~

Use a clean build directory for the cumulative preview patch. A stale incremental build can miss SY translation units, shader registration and embedded GLSL resources when a localized compiler dependency log is incomplete. Do not stack earlier preview patches.

## Packaging

For the verified distribution layout, extract a clean previous official SY add-on 0.2.2 into a staging directory called previous. Its runtime and PACKAGE.json supply the unchanged 5,446 runtime files shared by both workers. The packaging tool verifies every reused file including the preserved F12 executable. Copy the complete SOURCE_ONLY_SY_Render_0.1.2.zip into dist23. Run from SY_REPO with Python 3.11. Adjust paths to the staging directories if necessary.

~~~bat
python.exe tools\package.py ..\previous\sy_render ..\previous\sy_render\PACKAGE.json ..\dist23 "%SY_SRC%\..\b\bin\blender.exe"
python.exe tools\source.py ..\dist23
~~~

The extra binary is packaged as runtime/sy_preview.exe, with its own SHA-256 in PACKAGE.json. To build the F12 binary and libraries from source, follow distribution-source/BUILD_FROM_SOURCE.md from the 0.1.2 companion. For a custom runtime, regenerate the original manifest, adjust the packaging fingerprints for the custom build and match the final worker's expected source revision. Compiler, build ID and timestamps can change executable hashes. The prebuilt fingerprints are for release verification.

## Regression tests

Run only with disposable profiles and scenes. Set SY_TEST_ROOT to a test folder with qa21, build/sy_render and tmp inside. Set TEMP and TMP to its tmp folder, BLENDER_USER_CONFIG, BLENDER_USER_DATAFILES, BLENDER_USER_SCRIPTS and BLENDER_USER_EXTENSIONS to private directories under qa21/zip-profile. Set SY_BASELINE to the previous sy_render folder, SY_DIST to dist23. Use tests/install.py with the official Blender background factory profile. See docs/QA_0.2.3_zh-TW.md for timing, interruption and quality checks. Rebuild the embedded GLSL resources after shader edits. The SY_ADDON_PROFILE_GPU diagnostic explicitly waits for GPU completion at each measured boundary. Exclude those runs from FPS results.
