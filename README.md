# SY Render 0.2.6 · Blender 4.5 外掛

**[下載 Windows x64 安裝 ZIP](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_Render_0.2.6_Blender_4.5_Windows_x64.zip)**　｜　[範例與校驗碼](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.6)　｜　[安裝、更新與回復](docs/INSTALL_0.2.6_zh-TW.md)

在官方 Blender 4.5 的渲染引擎清單選 **SY Render**。外掛隨附獨立的 SY 核心，保留原有的 EEVEE 和 Cycles。視圖右上角第四顆球可漸進預覽，F12 使用獨立的成品設定。

![Nocturne · 沿用 SY Render 0.2.4 F12，1280 × 800、64 取樣](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_View_Nocturne.png)

[下載 Nocturne 場景](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_Demo_Nocturne.blend) · [玻璃](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_Demo_Glass.blend) · [棚拍霧](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SY_Demo_Studio.blend)

## 開始使用

1. 在「編輯 → 偏好設定 → 附加元件 → 從磁碟安裝」選上方的完整外掛 ZIP，啟用 SY Render。更新時先依[說明](docs/INSTALL_0.2.6_zh-TW.md)移除舊版。SOURCE_ONLY、Source code 和補丁是開發檔案。
2. 在渲染屬性選 SY Render，啟用渲染預覽。在支援的 NVIDIA RTX 上，「預覽後端 → 自動」會優先用 Vulkan。若需比對舊版用色或遇到顯示問題，可選 OpenGL。
3. 展開「SY Render → 光照與表面 → 電影光照細節」，按「套用電影光照」。分層反射、有色半影、體積逆光與玻璃色散可個別調整。「原始光照」把四個增益歸零，沿用原本的 F12 核心。既有場景預設維持原光照。上圖的 Nocturne 另有場景專用燈光、材質、構圖和增益。

## 旋轉視角的速度

這次提升最大的是顯存吃緊的大場景重霧。單獨的大場景速度近乎持平。移動預覽保留原本的取樣設定，停下來仍跑滿 32 取樣，F12 使用獨立的成品設定。

| 連續旋轉，1280 × 720 | 0.2.5 FPS | 0.2.6 FPS | 中位數變化 | EEVEE 單輪 FPS |
| --- | ---: | ---: | ---: | ---: |
| 2,048 個連結副本、煙火與世界霧，體積解析度 1 | 4.17 | **8.67** | +108.0% | 2.33 |
| 煙火、110 個副本與世界霧，體積解析度 1 | 9.50 | **10.00** | +5.3% | 1.17 |
| 2,048 個連結副本，無霧 | 26.30 | **26.20** | -0.4% | 34.00 |

同一台 Windows 11 電腦，RTX 3050 Laptop 4 GB，官方 Blender 4.5.5。SY 透過外掛在 Vulkan 預覽，主程式與 EEVEE 使用 OpenGL。SY 列三輪中位數。EEVEE 的體積解析度 1 兩場只更新 14 和 7 個視角，桌面顯存峰值達 3,715 和 3,718 MiB。單輪結果只適用於這台電腦與這組設定。純副本場景 SY 約為 EEVEE 的 77%，尚有差距。

## 使用限制

高反差玻璃在單取樣移動時仍可能出現少量亮點。等完整預覽完成再比較材質。首次啟動、更新驅動或更換後端仍可能等待編譯。體積材質、前向透明或非均勻世界霧可能需要完整顯存。外掛不會自動調低體積解析度。

- [完整測試與限制](docs/QA_0.2.6_zh-TW.md) · [量測記錄](docs/evidence/0.2.6/summary.json)
- [技術背景](docs/RESEARCH_0.2.4_zh-TW.md) · [版本記錄](docs/CHANGELOG.md)

## 原始碼與授權

[GPL-3.0-or-later](COPYING)。重建需要 [0.2.6 外掛、累積補丁及測試](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.6/SOURCE_ONLY_SY_Render_0.2.6.zip) 和 [完整原生核心與相依原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip)。請參閱[建置說明](BUILD.md)。發布時請一併提供相符原始碼和授權。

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
