# SY Render 0.2.6｜官方 Blender 4.5 外掛

Windows x64。使用官方 Blender 的「渲染引擎 → SY Render」，按視圖右上第四顆球。初次建立場景和著色器時，左下角會顯示階段與經過時間。SY 核心隨外掛安裝，在獨立程序中運作。無需更換官方 Blender，EEVEE、Cycles 與原有專案可繼續使用。

## 安裝或更新

1. 下載 [SY_Render_0.2.6_Blender_4.5_Windows_x64.zip](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_Render_0.2.6_Blender_4.5_Windows_x64.zip)。保留 ZIP 原樣。`SOURCE_ONLY`、`Source code`、`sy_static.zip` 和 `.patch` 都不能裝為外掛。
2. 儲存專案，關閉其他 Blender 視窗。若裝有先前的 SY Render，先在偏好設定中停用它，移除舊版 SY Render，再重開 Blender。請保留自己的專案、烘焙與舊版安裝 ZIP。
3. 在官方 Blender 4.5 選「編輯 → 偏好設定 → 附加元件」，按右上角選單的「從磁碟安裝」，選取完整 ZIP，啟用 SY Render。若關閉了自動儲存偏好設定，請手動儲存。
4. 在渲染屬性選 SY Render。可從 [發行頁](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.6) 開啟 `SY_Demo_Nocturne.blend` 核對電影光照、`SY_Demo_Glass.blend` 核對玻璃或 `SY_Demo_Studio.blend` 核對霧。按數字鍵盤 0 看攝影機，再切換渲染預覽。停穩後等待完整取樣，按 F12 檢查成品。
5. 如需回復，停用並移除 0.2.6，重新啟動後從磁碟安裝 [0.2.5 版完整外掛](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.5)。

測試平台為 Windows 11 x64、官方 Blender 4.5.5 LTS、主程式使用 OpenGL、RTX 3050 Laptop 4 GB。需要可用的桌面圖形工作階段與足夠顯存。其他 4.5 小版本、AMD、Intel 及不同驅動的表現待驗證。本包未提供 Linux、macOS、ARM64 或 Blender 5 版本。中文介面和工具提示請在 Blender 偏好設定的翻譯選項中啟用。提供繁中、簡中和英文。

## 0.2.6 更新

- 主程式可繼續使用 OpenGL。SY 的 Vulkan 預覽在解析度 1、均勻世界霧配合局部煙火等條件下，可以減少重複的體積資料。若局部介質超出預測範圍，會於同一取樣重算完整資料。複雜體積材質、前向透明或高解析度仍可能用盡顯存。
- 符合條件的大型場景會共用完全相同的世界空間法線，保留 UV、物件屬性與光照連結。移動視角時沿用既有取樣偏好，停下後完成預覽。F12 依成品取樣與體積解析度執行。
- 開啟同一專案更新後，請在同一視角等候完整取樣再比較。若遇到異常，可切至 OpenGL 預覽並保留版本、顯卡、驅動、體積設定、預覽與 F12 截圖供比對。

## 視圖和光照

- 在「SY Render → 預覽後端」選「自動」。偵測到 NVIDIA RTX 時優先使用 Vulkan，其餘預設用 OpenGL。Vulkan 查詢功能不可用時仍可走軟體幾何查詢。預覽程序失敗時會嘗試切換 OpenGL。若顯示有異，可直接選 OpenGL 並重新同步。
- 「光照與表面 → 電影光照細節」提供「套用電影光照」和「原始光照」。四個滑桿可個別調整。預設全為 0，保留原照明。這些設定會影響預覽和 F12，不改變取樣數、體積解析度、場景燈或材質節點。
- 分層 GGX 反射調整畫面外世界交點的粗糙表面與玻璃響應。半影回光為部分遮蔽的表面補入色彩。玻璃色散在合適的螢幕內折射交界分開三個色帶。體積逆光輪廓加強受逆光照射的霧。不同場景不一定同時出現四種效果。
- 視圖和成品各有取樣與體積解析度。移動時取樣目標最大降幅預設 25%，可以調到 0%。畫面會先顯示首個取樣，之後逐步精算。新視角會取消過時的結果。快速移動時的暫時畫面尚無完整攝影機景深，靜止後補算。F12 使用成品設定，預覽降幅不參與。
- 播放預設沿用 Blender 同步設定，也可用逐幀檢視按鈕。建議只開一個渲染視圖。體積解析度 1 仍可能耗盡顯存，不會自動降級。需要保留高成品解析度時可單獨調整預覽。
- 複雜節點、外部貼圖、變形、快取更新或預覽不同步時，用「重新同步 SY 場景」。未儲存的外部資源和未烘焙的模擬可能無法傳到隔離程序。請保留原始烘焙，在專案副本上測試。合成、動態模糊與鏡頭成品請用 F12 核對。
- 若只有灰色，先看左下角進度、視圖層的可見性和輸出訊息。最近一次啟動的分段秒數在 Blender 4.5 使用者資料的 `datafiles/sy_render_last_startup.json`。新材質、更新驅動、首次開啟和切換後端仍可能需要較久。

## 散布

GPL-3.0-or-later。原始成品核心為 `1d5ee7b6b8e9`。互動預覽及啟用新增光照的成品使用 `sy_preview.exe`，F12 均使用 OpenGL。請一併提供 [0.2.6 原始碼與補丁](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SOURCE_ONLY_SY_Render_0.2.6.zip)、[完整 SY 原生核心和相依原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip)、授權和建置說明。
