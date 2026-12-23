# Native source

Base Blender commit: `836beaaf597a4e32fdab207e461c5ce542271db2`. SY Render commit: `1d5ee7b6b8e931b98620aa7f852ae451ba32818b`.

The patch records the full tracked difference. The release's `SOURCE_ONLY_SY_Render_0.1.2.zip` contains the corresponding complete source tree, third-party sources and build information.

Use `SY-Render-0.2.4-preview.patch` once on the complete SY tree above. The patch is cumulative and applies independently of previous preview patches. It includes SY drawing code, the isolated Vulkan ray query integration in GHOST and the GPU backend, and control plumbing for the optional cinematic response. It does not replace the host Blender executable or patch EEVEE or Cycles. Default F12 jobs use the original SY executable. F12 jobs with the new controls enabled use the updated executable in background OpenGL mode. See [BUILD.md](../../BUILD.md).
