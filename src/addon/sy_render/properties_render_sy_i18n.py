# SPDX-FileCopyrightText: 2026 SY Render contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""SY-only contexts; Blender preferences control UI/tooltips and English fallback."""
import bpy

TRANSLATIONS = {'zh_HANS': {('SY_RENDER', 'Account for attenuation of light inside the volume'): '计算光在体积内部的衰减与遮蔽',
             ('SY_RENDER', 'Apply the selected SY quality budget'): '应用所选的 SY 品质预算',
             ('SY_RENDER', 'Balanced'): '平衡',
             ('SY_RENDER', 'Choose the sample and ray resolution budget'): '选择采样数与光线分辨率预算',
             ('SY_RENDER', 'Cinematic'): '电影品质',
             ('SY_RENDER', 'Cinematic Lighting'): '电影感光照',
             ('SY_RENDER', 'Distribute perspective volume slices between near and far distances'): '配置透视体积网格近端与远端的切片分布',
             ('SY_RENDER', 'Eight pixels per cell'): '每个单元八个像素',
             ('SY_RENDER', 'Enhance backlighting in thin SSS surfaces while keeping thick areas opaque'): '增强薄层次表面散射的逆光，厚处保持遮蔽',
             ('SY_RENDER', 'Far distance of the volume grid'): '体积网格的远端距离',
             ('SY_RENDER', 'Fast'): '快速',
             ('SY_RENDER', 'Fast Indirect Lighting'): '快速间接光照',
             ('SY_RENDER', 'Fast preview'): '快速预览',
             ('SY_RENDER', 'Four pixels per cell'): '每个单元四个像素',
             ('SY_RENDER', 'Full'): '完整',
             ('SY_RENDER', 'Glass Recovery'): '玻璃未命中修复',
             ('SY_RENDER', 'Glossy Detail'): '光泽细节',
             ('SY_RENDER', 'Half'): '一半',
             ('SY_RENDER', 'Internal Glass Transport'): '玻璃内部光路',
             ('SY_RENDER', 'Jitter shadows in the rendered viewport'): '在渲染视图中抖动采样柔和阴影',
             ('SY_RENDER', 'Lower memory and render cost'): '降低内存与渲染成本',
             ('SY_RENDER', 'Near distance of the volume grid'): '体积网格的近端距离',
             ('SY_RENDER', 'Number of depth slices used for volume integration'): '体积积分使用的深度切片数',
             ('SY_RENDER', 'Number of rays used for shadow sampling'): '阴影采样使用的光线数',
             ('SY_RENDER', 'Number of steps used when tracing shadows'): '追踪阴影时使用的步数',
             ('SY_RENDER', 'One pixel per cell'): '每个单元一个像素',
             ('SY_RENDER', 'One ray per pixel'): '每个像素一条光线',
             ('SY_RENDER', 'Pixel width of a volume cell; smaller values require more memory'): '每个体积单元的像素宽度；较小值使用更多内存',
             ('SY_RENDER', 'Precise Volume Transport'): '精确体积光传输',
             ('SY_RENDER', 'Precision of screen-space ray intersections'): '屏幕空间光线交点的精度',
             ('SY_RENDER', 'Preserve faint emission and accurately reconstruct partial volume segments'): '保留微弱发光并精确重建部分体积区段',
             ('SY_RENDER', 'Preserve fine glossy reflections; moving surfaces may reveal more noise'): '保留精细光泽反射；移动表面可能显示更多噪点',
             ('SY_RENDER', 'Quality Preset'): '品质预设',
             ('SY_RENDER', 'Quarter'): '四分之一',
             ('SY_RENDER', 'Recover diffuse bounce light and retain skin shaping; enabled by default'): '补回漫反射反弹光并保留皮肤塑形；默认启用',
             ('SY_RENDER', 'Recover glass rays using their actual direction and validated background depth'): '依据实际光线方向与已验证背景深度修复玻璃未命中',
             ('SY_RENDER', 'Reduce noise in traced reflections and transmission'): '降低反射与透射追踪的噪点',
             ('SY_RENDER', 'Reflection Denoise'): '反射降噪',
             ('SY_RENDER', 'Reflection Resolution'): '光线追踪分辨率',
             ('SY_RENDER', 'Render Samples'): '渲染采样',
             ('SY_RENDER', 'Resolution of traced surface rays'): '表面追踪光线的分辨率',
             ('SY_RENDER', 'Retain a small light-colored bounce response in diffuse shadows'): '在漫反射阴影中保留少量光源色反弹近似',
             ('SY_RENDER', 'Roughness threshold for traced rays and fast indirect lighting'): '光线追踪与快速间接光照的粗糙度分界',
             ('SY_RENDER', 'SY Render Quality'): 'SY Render 品质',
             ('SY_RENDER', 'Samples used for the final image'): '最终图像使用的采样数',
             ('SY_RENDER', 'Samples used for the rendered viewport'): '渲染视图使用的采样数',
             ('SY_RENDER', 'Screen Reflections & Transmission'): '屏幕反射与透射',
             ('SY_RENDER', 'Shadow Color'): '阴影色彩',
             ('SY_RENDER', 'Shadow Rays'): '阴影光线数',
             ('SY_RENDER', 'Shadow Steps'): '阴影追踪步数',
             ('SY_RENDER', 'Sixteen pixels per cell'): '每个单元十六个像素',
             ('SY_RENDER', 'Steps used to sample self-shadowing inside volumes'): '采样体积内部自身阴影的步数',
             ('SY_RENDER', 'Thin Skin Transmission'): '薄皮肤透光',
             ('SY_RENDER', 'Trace Precision'): '追踪精度',
             ('SY_RENDER', 'Trace screen reflections and transmission with probe fallback'): '追踪屏幕反射与透射，未命中时使用光照探针',
             ('SY_RENDER', 'Trace up to four internal reflections in clear spherical thickness with Fresnel weights'): '以菲涅耳权重计算清澈球形厚度内最多四次反射',
             ('SY_RENDER', 'Traced Roughness'): '追踪粗糙度上限',
             ('SY_RENDER', 'Two pixels per cell'): '每个单元两个像素',
             ('SY_RENDER', 'Use the fast indirect lighting approximation'): '使用快速间接光照近似',
             ('SY_RENDER', 'Viewport Samples'): '视图采样',
             ('SY_RENDER', 'Viewport Soft Shadows'): '视图柔和阴影',
             ('SY_RENDER', 'Volume Distribution'): '体积切片分布',
             ('SY_RENDER', 'Volume End'): '体积结束距离',
             ('SY_RENDER', 'Volume Resolution'): '体积分辨率',
             ('SY_RENDER', 'Volume Shadow Steps'): '体积阴影步数',
             ('SY_RENDER', 'Volume Shadows'): '体积阴影',
             ('SY_RENDER', 'Volume Start'): '体积起始距离',
             ('SY_RENDER', 'Volume Steps'): '体积深度步数',
             ('SY_RENDER', 'Volumes and Effects'): '体积与特效'},
 'zh_HANT': {('SY_RENDER', 'Account for attenuation of light inside the volume'): '計算光在體積內部的衰減與遮蔽',
             ('SY_RENDER', 'Apply the selected SY quality budget'): '套用選取的 SY 品質預算',
             ('SY_RENDER', 'Balanced'): '平衡',
             ('SY_RENDER', 'Choose the sample and ray resolution budget'): '選擇採樣數與光線解析度預算',
             ('SY_RENDER', 'Cinematic'): '電影品質',
             ('SY_RENDER', 'Cinematic Lighting'): '電影感光照',
             ('SY_RENDER', 'Distribute perspective volume slices between near and far distances'): '配置透視體積網格近端與遠端的切片分布',
             ('SY_RENDER', 'Eight pixels per cell'): '每個單元八個像素',
             ('SY_RENDER', 'Enhance backlighting in thin SSS surfaces while keeping thick areas opaque'): '增強薄層次表面散射的逆光，厚處維持遮蔽',
             ('SY_RENDER', 'Far distance of the volume grid'): '體積網格的遠端距離',
             ('SY_RENDER', 'Fast'): '快速',
             ('SY_RENDER', 'Fast Indirect Lighting'): '快速間接光照',
             ('SY_RENDER', 'Fast preview'): '快速預覽',
             ('SY_RENDER', 'Four pixels per cell'): '每個單元四個像素',
             ('SY_RENDER', 'Full'): '完整',
             ('SY_RENDER', 'Glass Recovery'): '玻璃落空修復',
             ('SY_RENDER', 'Glossy Detail'): '光澤細節',
             ('SY_RENDER', 'Half'): '一半',
             ('SY_RENDER', 'Internal Glass Transport'): '玻璃內部光路',
             ('SY_RENDER', 'Jitter shadows in the rendered viewport'): '在渲染視窗中抖動採樣柔和陰影',
             ('SY_RENDER', 'Lower memory and render cost'): '降低記憶體與渲染成本',
             ('SY_RENDER', 'Near distance of the volume grid'): '體積網格的近端距離',
             ('SY_RENDER', 'Number of depth slices used for volume integration'): '體積積分使用的深度切片數',
             ('SY_RENDER', 'Number of rays used for shadow sampling'): '陰影採樣使用的光線數',
             ('SY_RENDER', 'Number of steps used when tracing shadows'): '追蹤陰影時使用的步數',
             ('SY_RENDER', 'One pixel per cell'): '每個單元一個像素',
             ('SY_RENDER', 'One ray per pixel'): '每個像素一條光線',
             ('SY_RENDER', 'Pixel width of a volume cell; smaller values require more memory'): '每個體積單元的像素寬度；較小值使用更多記憶體',
             ('SY_RENDER', 'Precise Volume Transport'): '精確體積光傳輸',
             ('SY_RENDER', 'Precision of screen-space ray intersections'): '畫面空間光線交點的精度',
             ('SY_RENDER', 'Preserve faint emission and accurately reconstruct partial volume segments'): '保留微弱發光並精確重建部分體積區段',
             ('SY_RENDER', 'Preserve fine glossy reflections; moving surfaces may reveal more noise'): '保留細緻光澤反射；移動表面可能顯示更多雜訊',
             ('SY_RENDER', 'Quality Preset'): '品質預設',
             ('SY_RENDER', 'Quarter'): '四分之一',
             ('SY_RENDER', 'Recover diffuse bounce light and retain skin shaping; enabled by default'): '補回漫反射反彈光並保留皮膚塑形；預設啟用',
             ('SY_RENDER', 'Recover glass rays using their actual direction and validated background depth'): '依實際光線方向與已驗證背景深度修復玻璃落空',
             ('SY_RENDER', 'Reduce noise in traced reflections and transmission'): '降低反射與透射追蹤的雜訊',
             ('SY_RENDER', 'Reflection Denoise'): '反射降噪',
             ('SY_RENDER', 'Reflection Resolution'): '光線追蹤解析度',
             ('SY_RENDER', 'Render Samples'): '渲染採樣',
             ('SY_RENDER', 'Resolution of traced surface rays'): '表面追蹤光線的解析度',
             ('SY_RENDER', 'Retain a small light-colored bounce response in diffuse shadows'): '在漫反射陰影中保留少量光源色反彈近似',
             ('SY_RENDER', 'Roughness threshold for traced rays and fast indirect lighting'): '光線追蹤與快速間接光照的粗糙度分界',
             ('SY_RENDER', 'SY Render Quality'): 'SY Render 品質',
             ('SY_RENDER', 'Samples used for the final image'): '最終影像使用的採樣數',
             ('SY_RENDER', 'Samples used for the rendered viewport'): '渲染視窗使用的採樣數',
             ('SY_RENDER', 'Screen Reflections & Transmission'): '畫面反射與透射',
             ('SY_RENDER', 'Shadow Color'): '陰影色彩',
             ('SY_RENDER', 'Shadow Rays'): '陰影光線數',
             ('SY_RENDER', 'Shadow Steps'): '陰影追蹤步數',
             ('SY_RENDER', 'Sixteen pixels per cell'): '每個單元十六個像素',
             ('SY_RENDER', 'Steps used to sample self-shadowing inside volumes'): '採樣體積內部自身陰影的步數',
             ('SY_RENDER', 'Thin Skin Transmission'): '薄皮膚透光',
             ('SY_RENDER', 'Trace Precision'): '追蹤精度',
             ('SY_RENDER', 'Trace screen reflections and transmission with probe fallback'): '追蹤畫面反射與透射，落空時使用光照探針',
             ('SY_RENDER', 'Trace up to four internal reflections in clear spherical thickness with Fresnel weights'): '以菲涅耳權重計算清澈球形厚度內最多四次反射',
             ('SY_RENDER', 'Traced Roughness'): '追蹤粗糙度上限',
             ('SY_RENDER', 'Two pixels per cell'): '每個單元兩個像素',
             ('SY_RENDER', 'Use the fast indirect lighting approximation'): '使用快速間接光照近似',
             ('SY_RENDER', 'Viewport Samples'): '視窗採樣',
             ('SY_RENDER', 'Viewport Soft Shadows'): '視窗柔和陰影',
             ('SY_RENDER', 'Volume Distribution'): '體積切片分布',
             ('SY_RENDER', 'Volume End'): '體積結束距離',
             ('SY_RENDER', 'Volume Resolution'): '體積解析度',
             ('SY_RENDER', 'Volume Shadow Steps'): '體積陰影步數',
             ('SY_RENDER', 'Volume Shadows'): '體積陰影',
             ('SY_RENDER', 'Volume Start'): '體積起始距離',
             ('SY_RENDER', 'Volume Steps'): '體積深度步數',
             ('SY_RENDER', 'Volumes and Effects'): '體積與特效'}}

def register_translations():
    # Safe during script reload: only remove this module's own catalogue.
    bpy.app.translations.unregister(__name__)
    bpy.app.translations.register(__name__, TRANSLATIONS)

def unregister_translations():
    bpy.app.translations.unregister(__name__)

TRANSLATIONS['zh_HANT'].update({
    ('SY_RENDER', 'Custom Volume Range'): '自訂體積範圍',
    ('SY_RENDER', 'Use manual near and far distances instead of camera clipping'): '使用手動近端與遠端距離，取代相機裁切範圍',
})
TRANSLATIONS['zh_HANS'].update({
    ('SY_RENDER', 'Custom Volume Range'): '自定义体积范围',
    ('SY_RENDER', 'Use manual near and far distances instead of camera clipping'): '使用手动近端与远端距离，代替相机裁切范围',
})

# Only unique SY tooltip keys enter Blender's default tooltip context.
for locale, entries in TRANSLATIONS.items():
    additions = {
        'zh_HANT': {
            'Render Volume Resolution': '渲染體積解析度',
            'Viewport Volume Resolution': '視窗體積解析度',
            'Pixel width of a viewport volume cell; independent of final rendering': '視窗體積單元的像素寬度；與最終渲染分開設定',
        },
        'zh_HANS': {
            'Render Volume Resolution': '渲染体积分辨率',
            'Viewport Volume Resolution': '视图体积分辨率',
            'Pixel width of a viewport volume cell; independent of final rendering': '视图体积单元的像素宽度；与最终渲染分开设置',
        },
    }[locale]
    entries.update({('SY_RENDER', key): value for key, value in additions.items()})
    for (context, key), value in list(entries.items()):
        if context == 'SY_RENDER':
            entries[('SY_RENDER', 'SY Render: '+key)] = value
            entries[('*', 'SY Render: '+key)] = value

TRANSLATIONS['zh_HANT'][('*', 'SY volume memory guard: requested 1:{}, using 1:{} to fit the volume grid budget.')] = 'SY 體積記憶體保護：要求 1:{}，改用 1:{} 以符合體積網格預算。'
TRANSLATIONS['zh_HANS'][('*', 'SY volume memory guard: requested 1:{}, using 1:{} to fit the volume grid budget.')] = 'SY 体积内存保护：要求 1:{}，改用 1:{} 以符合体积网格预算。'

_BLOOM_TEXTS = {
    'zh_HANT': {
        'Bloom': '輝光', 'Bloom Strength': '輝光強度', 'Bloom Threshold': '輝光門檻', 'Bloom Decay Length': '輝光衰減距離',
        'Enable an HDR glow with an exponential radial falloff': '啟用具有指數徑向衰減的 HDR 光暈',
        'Amount of glow added around bright surfaces': '在明亮表面周圍加入的輝光量',
        'Scene-linear brightness above which surfaces produce glow': '表面產生輝光所需超過的場景線性亮度',
        'Distance where the radial glow falls to one over e, as a percentage of image height': '徑向輝光衰減至約 36.8% 的距離，以影像高度百分比表示',
    },
    'zh_HANS': {
        'Bloom': '辉光', 'Bloom Strength': '辉光强度', 'Bloom Threshold': '辉光阈值', 'Bloom Decay Length': '辉光衰减距离',
        'Enable an HDR glow with an exponential radial falloff': '启用具有指数径向衰减的 HDR 光晕',
        'Amount of glow added around bright surfaces': '在明亮表面周围加入的辉光量',
        'Scene-linear brightness above which surfaces produce glow': '表面产生辉光所需超过的场景线性亮度',
        'Distance where the radial glow falls to one over e, as a percentage of image height': '径向辉光衰减至约 36.8% 的距离，以图像高度百分比表示',
    },
}
for locale, entries in _BLOOM_TEXTS.items():
    for key, value in entries.items():
        TRANSLATIONS[locale][('SY_RENDER', key)] = value
        TRANSLATIONS[locale][('SY_RENDER', 'SY Render: '+key)] = value
        TRANSLATIONS[locale][('*', 'SY Render: '+key)] = value

_Q8_TEXTS = {
 'zh_HANT': {
  'Bloom Amplitude (a)': '輝光振幅 (a)', 'Bloom Falloff': '輝光衰減模式', 'Bloom Decay Rate (k)': '輝光衰減係數 (k)',
  'Decay Length': '衰減長度', 'Exponential Coefficient': '指數係數', 'Emissive Plane Lighting': '發光平面照明',
  'Use exp(-r/L) with an adjustable decay length': '使用 exp(-r/L)，可調整衰減長度',
  'Use g(r)=a*exp(-k*r) with adjustable amplitude and decay rate': '使用 g(r)=a·exp(-k·r)，可調整振幅與衰減係數',
  'Choose the exponential falloff control': '選擇指數衰減的控制方式',
  'Exponential decay rate per percentage point of image height; larger values make a tighter glow': '每一影像高度百分點的指數衰減係數；數值越大，光暈越集中',
  'Illuminate diffuse surfaces and volumes from constant rectangular emission planes, up to sixteen planes': '由固定發光材質的矩形平面照亮漫反射表面與體積，最多十六個平面',
 },
 'zh_HANS': {
  'Bloom Amplitude (a)': '辉光振幅 (a)', 'Bloom Falloff': '辉光衰减模式', 'Bloom Decay Rate (k)': '辉光衰减系数 (k)',
  'Decay Length': '衰减长度', 'Exponential Coefficient': '指数系数', 'Emissive Plane Lighting': '发光平面照明',
  'Use exp(-r/L) with an adjustable decay length': '使用 exp(-r/L)，可调整衰减长度',
  'Use g(r)=a*exp(-k*r) with adjustable amplitude and decay rate': '使用 g(r)=a·exp(-k·r)，可调整振幅与衰减系数',
  'Choose the exponential falloff control': '选择指数衰减的控制方式',
  'Exponential decay rate per percentage point of image height; larger values make a tighter glow': '每一图像高度百分点的指数衰减系数；数值越大，光晕越集中',
  'Illuminate diffuse surfaces and volumes from constant rectangular emission planes, up to sixteen planes': '由固定发光材质的矩形平面照亮漫反射表面与体积，最多十六个平面',
 },
}
for locale, entries in _Q8_TEXTS.items():
 for key, value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER', key)] = value
  TRANSLATIONS[locale][('SY_RENDER', 'SY Render: '+key)] = value
  TRANSLATIONS[locale][('*', 'SY Render: '+key)] = value
for entries in TRANSLATIONS.values():
 entries.pop(('*', 'SY volume memory guard: requested 1:{}, using 1:{} to fit the volume grid budget.'), None)

_Q10_TEXTS = {
 'zh_HANT': {
  'Emissive Mesh Lighting': '發光網格照明',
  'Curved Mesh Light Detail': '曲面發光細節', 'Mesh Light Budget': '網格光源數量上限',
  'Illuminate surfaces and fog from constant emission rectangles, triangles and closed convex meshes': '由固定發光材質的矩形、三角形與封閉凸形網格照亮表面及霧',
  'Maximum directional light patches per closed convex emitter': '每個封閉凸形發光物件的最多方向光源片數',
  'More patches improve curved emission at higher render cost; rectangles are unchanged': '較多光源片提高曲面發光細節並增加渲染成本；矩形不受影響',
  'Maximum extra light patches for nonrectangular emitters': '非矩形發光物件的額外光源片總數上限',
  'Explicit scene limit for triangle and convex emission lights; excess whole emitters are skipped and reported': '三角形與凸形照明的明確場景數量上限；超額物件整個略過並顯示提示',
  'Mesh light budget reached; some emitters are not illuminating the scene': '網格光源已達數量上限；部分發光物件未提供場景照明',
 },
 'zh_HANS': {
  'Emissive Mesh Lighting': '发光网格照明',
  'Curved Mesh Light Detail': '曲面发光细节', 'Mesh Light Budget': '网格光源数量上限',
  'Illuminate surfaces and fog from constant emission rectangles, triangles and closed convex meshes': '由固定发光材质的矩形、三角形与封闭凸形网格照亮表面及雾',
  'Maximum directional light patches per closed convex emitter': '每个封闭凸形发光物体的最多方向光源片数',
  'More patches improve curved emission at higher render cost; rectangles are unchanged': '较多光源片提高曲面发光细节并增加渲染成本；矩形不受影响',
  'Maximum extra light patches for nonrectangular emitters': '非矩形发光物体的额外光源片总数上限',
  'Explicit scene limit for triangle and convex emission lights; excess whole emitters are skipped and reported': '三角形与凸形照明的明确场景数量上限；超额物体整个略过并显示提示',
  'Mesh light budget reached; some emitters are not illuminating the scene': '网格光源已达数量上限；部分发光物体未提供场景照明',
 },
}
for locale, entries in _Q10_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q11_TEXTS = {
 'zh_HANT': {
  'Fire Volume Lighting': '火焰體積照明', 'Fire Light Detail': '火焰照明細節',
  'Illuminate surfaces and fog from evaluated gas flames with constant Principled Volume blackbody inputs': '由已求值的氣體火焰與固定原理化體積黑體輸入照亮表面及霧',
  'Maximum light regions per gas domain': '每個氣體域的最多光源區域數',
  'World-space regions for base simulation flame lighting; more regions cost more and improve distribution': '用於基礎模擬火焰照明的世界空間區域；較多區域改善分布並增加成本',
 },
 'zh_HANS': {
  'Fire Volume Lighting': '火焰体积照明', 'Fire Light Detail': '火焰照明细节',
  'Illuminate surfaces and fog from evaluated gas flames with constant Principled Volume blackbody inputs': '由已求值的气体火焰与固定原理化体积黑体输入照亮表面及雾',
  'Maximum light regions per gas domain': '每个气体域的最多光源区域数',
  'World-space regions for base simulation flame lighting; more regions cost more and improve distribution': '用于基础模拟火焰照明的世界空间区域；较多区域改善分布并增加成本',
 },
}
for locale, entries in _Q11_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q13_TEXTS = {
 'zh_HANT': {
  'Fire Surface Lighting': '火焰表面照明',
  'Approximate glossy highlights and thin-surface lighting from flames': '由火焰產生近似的光澤高光與薄層透光',
 },
 'zh_HANS': {
  'Fire Surface Lighting': '火焰表面照明',
  'Approximate glossy highlights and thin-surface lighting from flames': '由火焰产生近似的光泽高光与薄层透光',
 },
}
for locale, entries in _Q13_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q13_SSS_TEXTS = {
 'zh_HANT': {
  'Auto SSS Thickness': '自動次表面厚度',
  'Estimate unlinked subsurface thickness from geometry shadows; linked thickness keeps priority': '從幾何陰影估計未連接的次表面厚度；已連接的厚度值優先',
 },
 'zh_HANS': {
  'Auto SSS Thickness': '自动次表面厚度',
  'Estimate unlinked subsurface thickness from geometry shadows; linked thickness keeps priority': '从几何阴影估计未连接的次表面厚度；已连接的厚度值优先',
 },
}
for locale, entries in _Q13_SSS_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q14_TEXTS = {
 'zh_HANT': {
  'Volume Backscatter': '體積背向散射',
  'Mix a broader reverse scattering lobe into anisotropic fog; zero keeps the material phase, this does not add light bounces': '在方向性霧中混入較寬的反向散射波瓣；零保留材質相位，不增加光線反彈',
 },
 'zh_HANS': {
  'Volume Backscatter': '体积背向散射',
  'Mix a broader reverse scattering lobe into anisotropic fog; zero keeps the material phase, this does not add light bounces': '在方向性雾中混入较宽的反向散射波瓣；零保留材质相位，不增加光线反弹',
 },
}
for locale, entries in _Q14_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q15_TEXTS = {
 'zh_HANT': {
  'World Emission Reflections': '世界空間發光反射',
  'Trace constant emissive mesh reflections and transmission outside the screen, with supported opaque mesh occlusion': '追蹤畫面外固定發光網格的反射與透射，並計算支援的不透明網格遮擋',
 },
 'zh_HANS': {
  'World Emission Reflections': '世界空间发光反射',
  'Trace constant emissive mesh reflections and transmission outside the screen, with supported opaque mesh occlusion': '追踪画面外固定发光网格的反射与透射，并计算支持的不透明网格遮挡',
 },
}
for locale, entries in _Q15_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q15_RAY_TEXTS = {
 'zh_HANT': {
  'Reflection & Transmission Rays': '反射與透射射線',
  'Enable reflection and transmission rays with screen tracing, optional world emission hits and probe fallback': '啟用反射與透射射線，可使用畫面追蹤、世界空間發光命中及光照探針後備',
 },
 'zh_HANS': {
  'Reflection & Transmission Rays': '反射与透射射线',
  'Enable reflection and transmission rays with screen tracing, optional world emission hits and probe fallback': '启用反射与透射射线，可使用画面追踪、世界空间发光命中及光照探针后备',
 },
}
for locale, entries in _Q15_RAY_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value


_Q17_TEXTS = {
 'zh_HANT': {
  'Volume Multiple Scattering': '體積多重散射',
  'Approximate light spreading through self-shadowed fog while respecting opaque blockers; zero restores single scattering': '近似補回自身遮蔽霧中的光線擴散，保留不透明物體遮擋；設為零恢復單次散射',
 },
 'zh_HANS': {
  'Volume Multiple Scattering': '体积多重散射',
  'Approximate light spreading through self-shadowed fog while respecting opaque blockers; zero restores single scattering': '近似补回自身遮蔽雾中的光线扩散，保留不透明物体遮挡；设为零恢复单次散射',
 },
}
for locale, entries in _Q17_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q18_TEXTS = {
 'zh_HANT': {
  'World Surface Transport': '世界空間材質光照',
  'Trace supported constant PBR surfaces outside the screen for reflections, transmission and diffuse bounce; complex hit materials retain probe fallback': '追蹤畫面外支援的固定 PBR 材質，計算反射、透射與漫反射反彈；命中複雜材質時保留探針後備',
 },
 'zh_HANS': {
  'World Surface Transport': '世界空间材质光照',
  'Trace supported constant PBR surfaces outside the screen for reflections, transmission and diffuse bounce; complex hit materials retain probe fallback': '追踪画面外支持的固定 PBR 材质，计算反射、透射与漫反射反弹；命中复杂材质时保留探针后备',
 },
}
for locale, entries in _Q18_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q19_TEXTS = {'zh_HANT': {'Reflection Detail Preservation': '反射細節保留', 'Preserve fine glossy reflections by narrowing spatial denoising; zero uses the previous filter, higher values may reveal more noise': '縮小空間降噪範圍以保留細緻反射；零使用先前濾波，較高值可能顯露較多雜訊', 'Unlimited': '不限制', 'No scene mesh patch budget; all supported emitters retain the selected detail and may cost substantially more': '不限制場景網格光源片數；所有支援發光體保留所選細節，耗時可能大幅增加', 'Scene limit for triangle and convex emission lights; zero is unlimited, finite limits skip and report excess whole emitters': '三角形與凸面發光的場景上限；零表示不限制，有限上限會略過並回報超額的完整發光體'}, 'zh_HANS': {'Reflection Detail Preservation': '反射细节保留', 'Preserve fine glossy reflections by narrowing spatial denoising; zero uses the previous filter, higher values may reveal more noise': '缩小空间降噪范围以保留细致反射；零使用先前滤波，较高值可能显露较多噪点', 'Unlimited': '不限制', 'No scene mesh patch budget; all supported emitters retain the selected detail and may cost substantially more': '不限制场景网格光源片数；所有支持发光体保留所选细节，耗时可能大幅增加', 'Scene limit for triangle and convex emission lights; zero is unlimited, finite limits skip and report excess whole emitters': '三角形与凸面发光的场景上限；零表示不限制，有限上限会略过并报告超额的完整发光体'}}
for locale, entries in _Q19_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value

_Q19_SHADOW_TEXTS = {'zh_HANT': {'Shadow Storage (MB)': '陰影儲存空間（MB）', 'Explicit shadow storage capacity in megabytes; larger pools hold more shadow pages without changing ray or map quality': '明確指定陰影儲存容量；較大空間可容納更多陰影頁，不改變射線或陰影貼圖品質', 'Shadow atlas capacity; selected size is used directly without automatic memory protection': '陰影圖集容量；直接使用所選大小，不自動執行記憶體保護'}, 'zh_HANS': {'Shadow Storage (MB)': '阴影存储空间（MB）', 'Explicit shadow storage capacity in megabytes; larger pools hold more shadow pages without changing ray or map quality': '明确指定阴影存储容量；较大空间可容纳更多阴影页，不改变射线或阴影贴图品质', 'Shadow atlas capacity; selected size is used directly without automatic memory protection': '阴影图集容量；直接使用所选大小，不自动执行内存保护'}}
for locale, entries in _Q19_SHADOW_TEXTS.items():
 for key,value in entries.items():
  TRANSLATIONS[locale][('SY_RENDER',key)]=value
  TRANSLATIONS[locale][('SY_RENDER','SY Render: '+key)]=value
  TRANSLATIONS[locale][('*','SY Render: '+key)]=value


_RC1_TEXTS = {'zh_HANT': {'Lighting and Surfaces': '光照與表面', 'Reflections and Glass': '反射與玻璃', 'Shadows': '陰影', 'Fire Lighting': '火焰照明', 'Trace supported opaque PBR and UV image materials outside the screen for reflections, transmission and diffuse bounce; unsupported hit materials retain probe fallback': '追蹤畫面外支援的不透明 PBR 與 UV 影像材質，計算反射、透射與漫反射反彈；不支援的命中材質保留探針後備'}, 'zh_HANS': {'Lighting and Surfaces': '光照与表面', 'Reflections and Glass': '反射与玻璃', 'Shadows': '阴影', 'Fire Lighting': '火焰照明', 'Trace supported opaque PBR and UV image materials outside the screen for reflections, transmission and diffuse bounce; unsupported hit materials retain probe fallback': '追踪画面外支持的不透明 PBR 与 UV 图像材质，计算反射、透射与漫反射反弹；不支持的命中材质保留探针后备'}}
for locale, entries in _RC1_TEXTS.items():
    for key, value in entries.items():
        TRANSLATIONS[locale][('SY_RENDER', key)] = value
        TRANSLATIONS[locale][('SY_RENDER', 'SY Render: ' + key)] = value
        TRANSLATIONS[locale][('*', 'SY Render: ' + key)] = value

_PREVIEW = (
    ('Preview Backend', '預覽後端', '预览后端'),
    ('Automatic', '自動', '自动'),
    ('Select the isolated SY viewport backend. Final renders always use the full OpenGL path',
     '為獨立 SY 預覽程序選擇後端。最終渲染一律使用完整 OpenGL 流程',
     '为独立 SY 预览进程选择后端。最终渲染一律使用完整 OpenGL 流程'),
    ('Prefer Vulkan on NVIDIA RTX and retry with OpenGL if the preview worker fails',
     'NVIDIA RTX 優先使用 Vulkan，預覽程序失敗時改用 OpenGL 重試',
     'NVIDIA RTX 优先使用 Vulkan，预览进程失败时改用 OpenGL 重试'),
    ('Use Vulkan ray queries when supported and the complete software tree otherwise',
     '裝置支援時使用 Vulkan 硬體光線查詢，否則使用完整軟體加速結構',
     '设备支持时使用 Vulkan 硬件光线查询，否则使用完整软件加速结构'),
    ('Use the OpenGL compatibility path in the preview worker',
     '讓預覽程序使用 OpenGL 相容模式', '让预览进程使用 OpenGL 兼容模式'),
    ('OpenGL fallback', '已切換至 OpenGL 相容模式', '已切换到 OpenGL 兼容模式'),
    ('Preparing shaders', '正在準備著色器', '正在准备着色器'),
    ('Cinematic Response', '電影光照細節', '电影光照细节'),
    ('Apply Cinematic Response', '套用電影光照', '应用电影光照'),
    ('Original Response', '原始光照', '原始光照'),
    ('Adjust only the four cinematic response sliders. Samples and volume resolution stay unchanged', '只調整四個電影光照滑桿，取樣與體積解析度保持不變', '只调整四个电影光照滑块，采样与体积分辨率保持不变'),
    ('Restore the four lighting controls to zero', '將四個光照控制項歸零', '将四个光照控制项归零'),
    ('Use the original lighting response', '使用原始光照', '使用原始光照'),
    ('Layered GGX Response', '分層 GGX 反射', '分层 GGX 反射'),
    ('Blend the original world-hit Fresnel with the integrated GGX response for rough reflections and glass receivers. Zero preserves the previous look', '混合原本的菲涅耳反射和整合多重散射的 GGX 反射，影響反射及透射光線命中的粗糙表面。設為零保留原貌', '混合原有的菲涅耳反射和包含多重散射的 GGX 反射，影响反射及透射光线命中的粗糙表面。设为零保留原貌'),
    ('Penumbra Bounce', '半影回光', '半影反弹光'),
    ('Add a bounded amount of colored bounce to partially shaded diffuse and skin surfaces. Fully blocked and fully lit endpoints stay fixed', '在漫反射與皮膚的半影補入有限的有色回光，全暗與全亮處保持原樣', '在漫反射和皮肤的半影加入有限的彩色反弹光，全暗与全亮处保持原样'),
    ('Glass Dispersion', '玻璃色散', '玻璃色散'),
    ('Separate red and blue refraction on visible receivers through smooth glass with thickness. Zero keeps the original sample',
     '透過有厚度的光滑玻璃，分別計算畫面內可見物體的紅藍折射偏移。設為零保留原取樣',
     '透过有厚度的光滑玻璃，分别计算画面内可见物体的红蓝折射偏移。设为零保留原采样'),
    ('Volumetric Rim', '體積逆光輪廓', '体积逆光轮廓'),
    ('Concentrate direct fog scattering toward backlights while preserving the total phase energy and average direction. Zero keeps the original phase', '將部分霧散射集中在逆光方向，保持相函數的總能量與平均方向。設為零保留原來的散射', '将部分雾散射集中到逆光方向，保持相函数的总能量与平均方向。设为零保留原有散射'),
    ('Max Sample Reduction', '移動時取樣目標最大降幅', '移动时采样目标最大降幅'),
    ('Limit the moving sample target reduction. First samples appear immediately even at zero',
     '限制移動時的取樣目標降幅。設為零仍會立刻顯示第一個有效樣本',
     '限制移动时的采样目标降幅。设为零仍会立刻显示第一个有效样本'),
    ('Match Final Samples and Volume', '預覽跟隨成品取樣與體積解析度', '预览跟随成品采样与体积分辨率'),
    ('Use final sample count and volume cell size in the preview only',
     '僅在預覽時套用成品的取樣數與體積格子尺寸', '仅在预览时套用成品的采样数与体积格子尺寸'),
    ('SY Frame Review', 'SY 逐幀檢視', 'SY 逐帧检查'),
    ('Wait for a fresh SY image before advancing each frame',
     '每幀先顯示新的 SY 影像再前進。按暫停停止逐幀檢視', '每帧先显示新的 SY 图像再前进。按暂停停止逐帧检查'),
    ('Refresh SY Scene', '重新同步 SY 場景', '重新同步 SY 场景'),
    ('Synchronize complex nodes, caches and geometry again',
     '重新同步複雜節點、快取與幾何體', '重新同步复杂节点、缓存与几何体'),
    ('Check rendered view and simulation cache', '請確認已啟用渲染視圖且模擬快取可用', '请确认已启用渲染视图且模拟缓存可用'),
    ('Syncing scene', '正在同步場景', '正在同步场景'),
    ('Restart Blender after updating SY Render', '更新 SY Render 後請重新啟動 Blender', '更新 SY Render 后请重新启动 Blender'),
    ('Submitted', '已送出取樣', '已提交采样'),
    ('First use can take longer while shaders compile', '初次編譯著色器可能需要較長時間', '首次编译着色器可能需要较长时间'),
    ('Loading scene', '正在載入場景', '正在加载场景'),
    ('Preparing view', '正在準備視圖', '正在准备视图'),
    ('Rendering first image', '正在計算首張影像與著色器', '正在计算首张图像与着色器'),
    ('No visible geometry in this view layer', '此視圖層沒有可見模型，僅顯示背景', '此视图层没有可见模型，仅显示背景'),
    ('Previous image', '暫時保留上一張', '暂时保留上一张'),
    ('Check cache or refresh SY scene', '請檢查快取或重新同步 SY 場景', '请检查缓存或重新同步 SY 场景'),
    ('Not enough space for preview', '暫存空間不足，無法預覽', '临时空间不足，无法预览'),
    ('Starting SY preview', '正在啟動 SY 預覽', '正在启动 SY 预览'),
    ('Frame', '幀', '帧'), ('Samples', '次取樣', '次采样'), ('Updating', '更新中', '更新中'),
    ('SY preview stopped', 'SY 預覽已停止，請重新同步', 'SY 预览已停止，请重新同步'),
    ('Preview error', '預覽錯誤', '预览错误'),
    ('Volume file missing', '缺少體積檔案', '缺少体积文件'),
    ('Simulation cache unavailable', '找不到模擬快取', '找不到模拟缓存'),
    ('Unbaked simulation', '未烘焙模擬', '未烘焙模拟'),
)
for key, traditional, simplified in _PREVIEW:
    for language, text in [('zh_HANT', traditional), ('zh_HANS', simplified)]:
        TRANSLATIONS[language][('SY_RENDER', key)] = text
        if len(key) > 28:
            TRANSLATIONS[language][('*', key)] = text
