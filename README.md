# SY Render 0.2.5 · Blender 4.5 外掛

**[下載 Windows x64 安裝 ZIP](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_Render_0.2.5_Blender_4.5_Windows_x64.zip)**　｜　[範例與校驗碼](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.5)　｜　[安裝、更新與回復](docs/INSTALL_0.2.5_zh-TW.md)

在官方 Blender 4.5 的渲染引擎清單選 **SY Render**。外掛隨附獨立的 SY 核心，保留原有的 EEVEE 和 Cycles。視圖右上角第四顆球可漸進預覽，F12 使用獨立的成品設定。

![Nocturne · 沿用 SY Render 0.2.4 F12，1280 × 800、64 取樣](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_View_Nocturne.png)

[下載 Nocturne 場景](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_Demo_Nocturne.blend) · [玻璃](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_Demo_Glass.blend) · [棚拍霧](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SY_Demo_Studio.blend)

## 開始使用

1. 在「編輯 → 偏好設定 → 附加元件 → 從磁碟安裝」選上方的完整外掛 ZIP，啟用 SY Render。更新時先依[說明](docs/INSTALL_0.2.5_zh-TW.md)移除舊版。SOURCE_ONLY、Source code 和補丁是開發檔案。
2. 在渲染屬性選 SY Render，啟用渲染預覽。在支援的 NVIDIA RTX 上，「預覽後端 → 自動」會優先用 Vulkan。若需比對舊版用色或遇到顯示問題，可選 OpenGL。
3. 展開「SY Render → 光照與表面 → 電影光照細節」，按「套用電影光照」。分層反射、有色半影、體積逆光與玻璃色散可個別調整。「原始光照」把四個增益歸零，沿用原本的 F12 核心。既有場景預設維持原光照。上圖的 Nocturne 另有場景專用燈光、材質、構圖和增益。

## 旋轉視角的速度

在官方 Blender 4.5.5、RTX 3050 Laptop 4 GB、1280 × 720 上實測。SY 每種場景連續旋轉三輪，表中為實際顯示新視角的 FPS 中位數。舊版和新版沿用相同網格、陰影步數和取樣設定。停穩後兩者均完成 32 取樣。

| 場景 | 0.2.4 | 0.2.5 | 同機 EEVEE 單輪 |
| --- | ---: | ---: | ---: |
| VDB 火焰、世界霧，體積解析度 1 | 8.67 | **9.50** | 0.50† |
| 2,048 個連結副本 | 25.40 | **25.90** | 43.90 |
| 2,048 個連結副本與煙霧，體積解析度 8 | 24.60 | **25.10** | 39.50 |

† 最高體積解析度下 EEVEE 只更新了 3 個視角，全桌面顯存一度達 3,728 MiB。此數字受硬體和測試設定限制。大場景的 SY 速度仍落後 EEVEE。另一次一分鐘混合場景旋轉測試中，SY 的第 99 百分位幀間隔從 60.9 ms 降到 48.1 ms。

## 玻璃與預覽穩定性

高反差玻璃場景完成 32 取樣後，Vulkan 與 OpenGL 差異超過 8 個色階的像素，正面由 147 降到 1，斜角由 35 降到 3。兩個後端均更新了間接光取樣。移動時仍可能有亮邊和噪點，單取樣在部分旋轉路徑仍有較大的跨後端差異。本版也修正了超過快取容量時預覽中斷的問題。

- [完整測試與限制](docs/QA_0.2.5_zh-TW.md) · [量測記錄](docs/evidence/0.2.5/summary.json)
- [技術背景](docs/RESEARCH_0.2.4_zh-TW.md) · [版本記錄](docs/CHANGELOG.md)

## 原始碼與授權

[GPL-3.0-or-later](COPYING)。重建需要 [0.2.5 外掛、累積補丁及測試](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.5/SOURCE_ONLY_SY_Render_0.2.5.zip) 和 [完整原生核心與相依原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip)。請參閱[建置說明](BUILD.md)。發布時請一併提供相符原始碼和授權。

## 歷史版本 0.1.2

SY Render 是基於 Blender 4.5.5 LTS 的獨立 GPU 渲染引擎。這個儲存庫保存 Windows x64 的最終原生版、官方 Blender 4.5 的 0.1.2 外掛版，以及對應的 GPL 原始碼。

到 [v0.1.2 發行頁](https://github.com/SpringYearn/SY-Render/releases/tag/v0.1.2) 選擇下載。

| 下載檔 | 使用方式 |
| --- | --- |
| `SY_Render_Native_4.5.5_Windows_x64.zip` | 解壓後執行其中的 `blender-launcher.exe`。在渲染引擎選單選擇 **SY Render**。 |
| `SY_Render_0.1.2_Blender_4.5_Windows_x64.zip` | 在官方 Blender 4.5 的「偏好設定 → 附加元件 → 從磁碟安裝」選取壓縮檔，接著啟用 **SY Render**。 |
| `SOURCE_ONLY_SY_Render_0.1.2.zip` | 含完整對應原始碼、建置紀錄、授權與依賴來源。解壓後查閱 `distribution-source/BUILD_FROM_SOURCE.md`。 |

原生版含自己的 `portable` 資料夾。使用可寫入的解壓位置，設定即可與官方 Blender 分開存放。兩種安裝都可在渲染引擎選單選用 SY Render、EEVEE 或 Cycles。外掛版的渲染視圖會透過獨立 SY 核心更新畫面，移動視角時可能有數秒延遲。

本版測試環境為 Windows 11、Blender 4.5.5 與 NVIDIA RTX 3050 Laptop GPU。詳見 [外掛安裝說明](docs/INSTALL_0.1.2_zh-TW.md)。

原生程式來源提交為 `1d5ee7b6b8e931b98620aa7f852ae451ba32818b`。儲存庫內的 `src/addon` 對應外掛 Python 程式，`src/native` 提供基於 Blender 4.5.5 的核心差異。完整建置所需檔案以發行頁的來源包為準。保留原作者與第三方授權，詳見 [COPYING](COPYING) 及各套件中隨附的授權說明。
