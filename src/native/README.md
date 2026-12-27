# Native source

Base Blender commit: `836beaaf597a4e32fdab207e461c5ce542271db2`. SY Render commit: `1d5ee7b6b8e931b98620aa7f852ae451ba32818b`.

`Blender-4.5.5-to-SY-Render.patch` records the changes from Blender to the SY base. The [0.1.2 source archive](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip) already includes those changes in `Blender_SY_Render_1d5ee7b6b8e9.tar.xz`, along with third-party sources and build information.

For the 0.2.6 preview worker, apply [`SY-Render-0.2.6-preview.patch`](SY-Render-0.2.6-preview.patch) once to a clean extraction of that SY tree. The preview patch is cumulative. Skip the Blender-to-SY patch and all earlier preview patches. See the [Windows build commands](../../BUILD.md#native-preview-on-windows-x64) for the preflight check and build flags.

The preview patch includes SY drawing code, the isolated Vulkan ray query integration in GHOST and the GPU backend, and control plumbing for the optional cinematic response. It does not replace the host Blender executable or patch EEVEE or Cycles. Default F12 jobs use the original SY executable. F12 jobs with the new controls enabled use the updated executable in background OpenGL mode.
