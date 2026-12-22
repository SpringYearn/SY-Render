# SY Render 0.2.2 · Blender 4.5 外掛

**[下載 Windows x64 外掛 ZIP](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SY_Render_0.2.2_Blender_4.5_Windows_x64.zip)**　｜　[發行頁與範例](https://github.com/SpringYearn/SY-Render/releases/tag/v0.2.2)　｜　[安裝、更新與回復](docs/INSTALL_0.2.2_zh-TW.md)

在官方 Blender 4.5 的「算繪引擎」清單選擇 **SY Render**，按右上角第四顆球即可漸進預覽。外掛隨附獨立的 SY 核心，保留 EEVEE 與 Cycles。已在 Windows 11、Blender 4.5.5 LTS、OpenGL 與 RTX 3050 Laptop 4 GB 測試。

## 安裝與試用

1. 如果已安裝舊版 SY Render，先儲存工作，停用並移除舊版外掛，重開 Blender。
2. 在「編輯 → 偏好設定 → 附加元件 → 從磁碟安裝」選取上方的完整外掛 ZIP，直接啟用。請勿安裝 `SOURCE_ONLY` 或 GitHub 自動產生的 `Source code`。
3. 開啟 [玻璃棚拍](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SY_Demo_Glass.blend) 或 [體積霧棚拍](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SY_Demo_Studio.blend)，切換到渲染視圖，左下角會顯示載入階段和取樣進度。

| 玻璃棚拍 | 體積霧棚拍 |
| --- | --- |
| ![玻璃棚拍的 Blender 預覽](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SY_View_Glass.png) | ![體積霧棚拍的 Blender 預覽](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SY_View_Studio.png) |

## 這一版的改進

首次計算時，多種反射及折射組合共用著色器。切換到新視角後，預覽核心能在取樣之間中止過期的精算。大場景使用較小的光追索引，保留全部幾何、浮點邊界和原先取樣。預覽與 F12 可獨立設定。濃霧和大型場景持續旋轉時仍比 EEVEE 慢。詳見[實測數據與限制](docs/QA_0.2.2_zh-TW.md)和[修改紀錄](docs/CHANGELOG.md)。

## 原始碼與授權

依 [GPL-3.0-or-later](COPYING) 散布。重建或轉發時，請一併提供[外掛對應原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SOURCE_ONLY_SY_Render_0.2.2.zip)和[原生核心基底與依賴原始碼](https://github.com/SpringYearn/SY-Render/releases/download/v0.1.2/SOURCE_ONLY_SY_Render_0.1.2.zip)。另見[建置說明](BUILD.md)和[本版 SHA-256](https://github.com/SpringYearn/SY-Render/releases/download/v0.2.2/SHA256SUMS.txt)。

## 歷史版本 0.1.2

SY Render 是基於 Blender 4.5.5 LTS 的獨立 GPU 渲染引擎。這個儲存庫保存 Windows x64 的最終原生版、官方 Blender 4.5 的 0.1.2 外掛版，以及對應的 GPL 原始碼。

到 [v0.1.2 發行頁](https://github.com/SpringYearn/SY-Render/releases/tag/v0.1.2) 選擇下載。

| 下載檔 | 使用方式 |
| --- | --- |
| `SY_Render_Native_4.5.5_Windows_x64.zip` | 解壓後執行其中的 `blender-launcher.exe`。在渲染引擎選單選擇 **SY Render**。 |
| `SY_Render_0.1.2_Blender_4.5_Windows_x64.zip` | 在官方 Blender 4.5 的「偏好設定 → 附加元件 → 從磁碟安裝」選取壓縮檔，接著啟用 **SY Render**。 |
| `SOURCE_ONLY_SY_Render_0.1.2.zip` | 含完整對應原始碼、建置紀錄、授權與依賴來源。解壓後查閱 `distribution-source/BUILD_FROM_SOURCE.md`。 |

原生版含自己的 `portable` 資料夾。使用可寫入的解壓位置，設定即可與官方 Blender 分開存放。兩種安裝都可在渲染引擎選單選用 SY Render、EEVEE 或 Cycles。外掛版的渲染視圖會透過獨立 SY 核心更新畫面，移動視角時可能有數秒延遲。

本版測試環境為 Windows 11、Blender 4.5.5 與 NVIDIA RTX 3050 Laptop GPU。詳見 [外掛安裝說明](INSTALL_zh-TW.md)。

原生程式來源提交為 `1d5ee7b6b8e931b98620aa7f852ae451ba32818b`。儲存庫內的 `src/addon` 對應外掛 Python 程式，`src/native` 提供基於 Blender 4.5.5 的核心差異。完整建置所需檔案以發行頁的來源包為準。保留原作者與第三方授權；詳見 [COPYING](COPYING) 及各套件中隨附的授權說明。
