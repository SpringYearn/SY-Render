# SY Render 0.2.4 · Blender 4.5 外掛

**[下載 Windows x64 安裝 ZIP](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SY_Render_0.2.4_Blender_4.5_Windows_x64.zip)**　｜　[範例與校驗碼](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.4)　｜　[安裝、更新與回復](docs/INSTALL_0.2.4_zh-TW.md)

在官方 Blender 4.5 的渲染引擎清單選 **SY Render**。外掛隨附獨立的 SY 核心，保留原有的 EEVEE 和 Cycles。視圖右上角第四顆球可漸進預覽，F12 使用獨立的成品設定。

![Nocturne · SY Render 0.2.4 F12，1280 × 800、64 取樣](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SY_View_Nocturne.png)

[下載 Nocturne 場景](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SY_Demo_Nocturne.blend) · [玻璃](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SY_Demo_Glass.blend) · [棚拍霧](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SY_Demo_Studio.blend)

## 開始使用

1. 在「編輯 → 偏好設定 → 附加元件 → 從磁碟安裝」選上方的完整外掛 ZIP，啟用 SY Render。更新時先依[說明](docs/INSTALL_0.2.4_zh-TW.md)移除舊版。SOURCE_ONLY、Source code 和補丁是開發檔案。
2. 在渲染屬性選 SY Render，啟用渲染預覽。在支援的 NVIDIA RTX 上，「預覽後端 → 自動」會優先用 Vulkan。若需比對舊版用色或遇到顯示問題，可選 OpenGL。
3. 展開「SY Render → 光照與表面 → 電影光照細節」，按「套用電影光照」。分層反射、有色半影、體積逆光與玻璃色散可個別調整。「原始光照」把四個增益歸零，沿用原本的 F12 核心。既有場景預設維持原光照。上圖的 Nocturne 另有場景專用燈光、材質、構圖和增益。

## 旋轉視角的速度

Windows 11、官方 Blender 4.5.5 LTS、RTX 3050 Laptop 4 GB。視圖 1280 × 720，連續旋轉 6 秒，三輪中位數，單位為每秒顯示的新視角數。

| 場景 | SY 0.2.3 | SY 0.2.4 自動 | 同機 EEVEE |
| --- | ---: | ---: | ---: |
| 火焰、VDB 煙霧與世界霧 | 7.5 | **35.3** | 62.0 |
| 2,048 個連結副本 | 5.0 | **26.3** | 40.2 |
| 玻璃、金屬與反射 | 21.2 | **41.5** | 62.3 |

**把體積霧和 2,048 個連結副本放入同一個場景，持續轉動一分鐘**，SY 從 4.78 提升到 25.25 FPS。套用電影光照為 24.95 FPS，同機 EEVEE 為 36.70 FPS。每次建立新的 SY 快取，在另一個相同設定的霧場景中，附上 92 個預編譯模組後，首圖中位時間從 15.16 秒縮短到 5.39 秒。

移動中先顯示第一個取樣，停穩後回到 32 取樣。視圖尺寸、射線解析度、體積網格和陰影步數維持相同。EEVEE 使用相近的共用設定，光照模型與顯示途徑各有不同。最高體積解析度 1 在這台機器的 720p 霧場景仍約 8.7 FPS。Vulkan 與 OpenGL 在高反差玻璃和部分邊緣有局部差異。其他顯卡和驅動仍待驗證。

- [完整基準、首次編譯與畫質比對](docs/QA_0.2.4_zh-TW.md) · [量測資料](docs/evidence/0.2.4/summary.json)
- [渲染技術與設計取捨](docs/RESEARCH_0.2.4_zh-TW.md) · [版本記錄](docs/CHANGELOG.md)

## 原始碼與授權

[GPL-3.0-or-later](COPYING)。重建需要 [0.2.4 外掛、累積補丁及測試](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.4/SOURCE_ONLY_SY_Render_0.2.4.zip) 和 [完整原生核心與相依原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip)。請參閱[建置說明](BUILD.md)。發布時請一併提供相符原始碼和授權。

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
