# SY Render 0.2.4 的設計取捨

這輪目標為官方 Blender 4.5 的獨立附加元件。畫質方向取材自 Octane 的材質層次和 Unreal Engine 的即時光照。先維持場景既有的光照功能、視圖尺寸、收斂取樣、體積網格和陰影步數，再量連續移動中真正畫出的新視角。顯卡驅動、材質相容性和可用記憶體都會影響結果。各引擎的相同設定也不代表有完全一樣的運算量，測試方法見[同機測試](QA_0.2.4_zh-TW.md)。

## 設計資料如何影響實作

| 技術與原始資料 | 採用方式和限制 |
| --- | --- |
| [EEVEE 光線追蹤](https://docs.blender.org/manual/en/4.5/render/eevee/render_settings/raytracing.html)、[Blender 4.5 EEVEE](https://developer.blender.org/docs/release_notes/4.5/eevee/) | 沿用深度階層、材質閉包和選定的降噪。縮小重型著色器的工作集合，保留原先的視圖取樣和射線解析度。 |
| [Unreal Engine 5 Lumen](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine) | 先處理畫面內交點，再對缺少的部分查詢世界幾何。保留 SY 原本的材質與畫面外補光限制，不建立低解析度的表面快取。 |
| [Unreal 體積霧](https://dev.epicgames.com/documentation/unreal-engine/volumetric-fog-in-unreal-engine?lang=en-US)、[Frostbite 體積渲染](https://www.ea.com/frostbite/news/physically-based-unified-volumetric-rendering-in-frostbite) | 保留視錐分格、材質密度與光源陰影。利用確定不可見的深度區間、已知空的格子、相同切片存取和暫存資源壽命加速。對均勻世界霧重用常數資料，僅在可以確定所有介質為等向散射時省去相函數網格，局部發光超界時重算完整網格。快速旋轉期間不把不同鏡頭的歷史影像當成目前取樣。 |
| [AMD FidelityFX SSSR](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/stochastic-screen-space-reflections/) | 將命中的像素壓成工作清單，再用間接派發做材質、光影和玻璃傳輸。保留原始像素座標並重用命中的三角形、重心座標和交點資料。 |
| [NVIDIA RTX 實務](https://developer.nvidia.com/blog/best-practices-using-nvidia-rtx-ray-tracing/)、[Vulkan 射線走訪](https://docs.vulkan.org/spec/latest/chapters/raytraversal.html)、[GL_EXT_ray_query](https://github.com/KhronosGroup/GLSL/blob/main/extensions/ext/GLSL_EXT_ray_query.txt) | 相容時用硬體找出候選包圍盒，保留 SY 三角形測試、陰影群組、可見性與距離相同時的穩定順序。查詢功能不可用或硬體結構建立失敗時改走完整軟體樹。 |
| [PBRT 階層包圍盒](https://www.pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies)、[壓縮寬 BVH 研究](https://research.nvidia.com/index.php/publication/2017-07_efficient-incoherent-ray-traversal-gpus-through-compressed-wide-bvhs) | 分離交點與材質資料，對軟體樹緊密排列節點，保持座標精度。同一份評估後的細分網格只解析一次，各物件各自寫出三角形。採用多執行緒後仍按原有順序組裝。只有帶貼圖的三角形才需要額外的 UV 陣列，保留 FP32 的位置與 UV。 |
| [Filament 材質模型](https://google.github.io/filament/main/filament.html)、[PBRT 相函數](https://www.pbr-book.org/4ed/Volume_Scattering/Phase_Functions)、[HOYA 光學玻璃](https://www.hoya-opticalworld.com/english/technical/002.html) | 新增可選的積分 GGX 材質響應、有色半影補光、體積逆光與玻璃折射色散。色散由厚度、表面法線與折射率推算，使用 RGB 近似。僅在能確認畫面內接收面深度時偏移紅藍通道。 |
| [Cycles 效能設定](https://docs.blender.org/manual/en/4.5/render/cycles/render_settings/performance.html)、[Redshift GI](https://help.maxon.net/c4d/s26/en-us/Content/_REDSHIFT_/html/GI%2BEngines.html) | 復用經過驗證的場景、幾何與光源資料，分離即時工作和最終成品。沒有沿用跨視角的近似照度圖，以免改變間接光與陰影。 |
| [Octane 自適應取樣](https://docs.otoy.com/standaloneSE/AdaptiveSampling.html)、[ReSTIR GI](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing) | 保留原本移動時先呈現、停下後精算的策略。降低靜止取樣或重用未重新檢驗可見性的舊光路，會改變噪點、亮點或造成拖影，本版沒有這樣做。 |
| [UE 管線預備](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine)、[Vulkan SPIR-V](https://docs.vulkan.org/guide/latest/ways_to_provide_spirv.html)、[Arnold GPU](https://help.autodesk.com/cloudhelp/2024/ENU/AR-3DSMax/files/arnold-3dsmax/arnold_for_3ds_max_ax_arnold_gpu_html.html)、[OpenGL 編譯](https://wikis.khronos.org/opengl/Shader_Compilation) | 避免生成重複變體並攜帶可選的靜態 SPIR-V。完整生成來源的識別碼一致才會命中。沒有散布驅動二進位快取、專案貼圖或使用者的材質程式。驅動仍需完成裝置專用管線。 |
| [Khronos Pipeline Management](https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html)、[NVIDIA Vulkan](https://developer.nvidia.com/blog/vulkan-dos-donts/) | 只在隔離的 SY 預覽中，延後四個昂貴的運算管線，等確定實際場景的特化常數再交給驅動。混合貼圖測試中，建立時間超過 10 毫秒的相關記錄從 8 次降到 3 次。已快取和首次驅動編譯需分開解讀。 |
| [OpenGL 像素傳輸](https://wikis.khronos.org/opengl/Pixel_Buffer_Object)、[外部記憶體](https://registry.khronos.org/OpenGL/extensions/EXT/EXT_external_objects.txt) | 直接傳遞原生 RGBA16F 結果，先驗證讀回內容與主程式材質貼圖。無法使用快速路徑時保留原本資料傳輸。跨進程 GPU 外部資源共用還需要裝置配對、所有權轉移和安全的同步機制。 |

## 實驗中捨棄的做法

- 硬體原生三角形測試曾在邊緣射線得到與參考實作不同的結果。發行版僅用硬體列出候選，交點與遮蔽條件由 SY 檢查。
- 在 CPU 送出下一幀時重疊 GPU 讀回，部分測試略增吞吐量，卻讓輸入到顯示的延遲增大，沒有啟用。
- 將面光源陰影查詢提前或另寫矩形光快速路徑，連續旋轉的差異與測量波動接近，保留較簡單的共用程式。
- 在驅動中同時建立多條計算管線時，強制軟體樹測試發生過驅動崩潰，已移除該實驗。Vulkan 僅用於隔離的預覽程序。F12 使用 OpenGL。
- 這些功能不包含 Octane 的光譜路徑追蹤、UE 的 Lumen 或 Nanite 實作，也未整合其專有程式或資產。不同引擎的風格僅作為照明與材質設計方向。
