# Native source

Base Blender commit: `836beaaf597a4e32fdab207e461c5ce542271db2`. SY Render commit: `1d5ee7b6b8e931b98620aa7f852ae451ba32818b`.

The patch records the full tracked difference. The release's `SOURCE_ONLY_SY_Render_0.1.2.zip` contains the corresponding complete source tree, third-party sources and build information.

For the 0.2.3 preview worker, apply SY-Render-0.2.3-preview.patch **on top of** the full SY tree in the v0.1.2 source archive. The preview-only patch includes a missing standard header in GHOST for the Windows OpenGL build. No existing Blender EEVEE or Cycles source files are modified by the preview patch. The stock SY executable in the runtime remains the F12 worker. See ../../BUILD.md.
