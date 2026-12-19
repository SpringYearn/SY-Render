# Rebuild the SY Render 0.2.1 preview

The GPL source distribution consists of this repository snapshot and the unmodified native source companion SOURCE_ONLY_SY_Render_0.1.2.zip. Verify its SHA-256 against SHA256SUMS.txt. Its Blender_SY_Render_1d5ee7b6b8e9.tar.xz and dependencies are the corresponding source for the included native binary. See its distribution-source/BUILD_FROM_SOURCE.md for the original build instructions. The tracked native patch is unchanged from v0.1.2.

For a matching binary distribution use a verified copy of the original v0.1.2 runtime under build/sy_render/runtime and its original PACKAGE.json as the input manifest. The identical runtime in 0.2.0 also works. Copy the full SOURCE_ONLY_SY_Render_0.1.2.zip to dist21 before running source.py. From this repository with Python 3.11 run the following.

```powershell
python.exe tools/package.py ..\build\sy_render ..\original\sy_render\PACKAGE.json ..\dist21
python.exe tools/source.py ..\dist21
```

The packaging script accepts only the verified prebuilt runtime, hashes all 5,446 original runtime files and adds the new Python sources from src/addon/sy_render. It verifies extracted contents byte for byte. To use your own compiled native build, preserve its libraries and licenses and copy its installed files to the runtime directory next to the add-on code. Update the expected native commit in backend.py if rebuilding from another commit. Build hashes, timestamps, runtime dependencies and associated manifests can change for custom builds.

The QA scripts are development tools. Set the four BLENDER_USER_ directories CONFIG, SCRIPTS, DATAFILES and EXTENSIONS to private directories under the test root's qa21 folder. Set TMP and TEMP to its tmp folder. Do not run the test scripts in an active work session. They use disposable factory scenes. See docs/QA_0.2.1_zh-TW.md for the measured configuration and limitations.
