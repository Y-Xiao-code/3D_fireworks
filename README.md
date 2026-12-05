# Black Sky · 真实3D烟花

固定透视相机、深黑夜空、稀疏星光和真实月面纹理。普通多彩烟花与天女散花随机错峰升空；保留真实录音、连续三维拖尾、HDR、Bloom和原生逐帧导出。无爱心、牡丹、文字、建筑、地面、水面或音乐。默认没有画面UI。

## 启动

本机直接双击 run_high.bat，或：

```powershell
cd E:\3D_fireworks
.\fireworks_gpu.exe --quality high --fps 60
```

现有 vendor 已安装 Python 3.13 Windows 依赖。启动器请求 NVIDIA Optimus 高性能显卡；本机普通 Python 曾选中 Intel UHD，专用启动器实测使用 GTX 1660 Ti。启动器绑定本机 Python DLL，其他机器需按 gpu_launcher.c 调整路径重新编译，或安装 requirements.txt 并把 Python 指定为高性能显卡后运行 python main.py。需要 OpenGL 4.3、SSBO、Compute Shader、至少8个颜色附件、16个片段纹理单元。新增逐附件混合绑定针对当前 Windows 环境验证；没有验证其他操作系统。

F11 全屏；空格 高潮；R 重播；M 音效；P 暂停；F1 标题栏性能；1–4 粒子画质；Esc 退出。切换画质清空当前粒子池；相机固定。烟雾画质独立使用 --smoke-quality 或配置控制。

## 分辨率、帧率和导出

```powershell
.\fireworks_gpu.exe --width 1920 --height 1080 --fps 60
.\fireworks_gpu.exe --width 2560 --height 1440 --fps 120
.\fireworks_gpu.exe --width 3840 --height 2160 --fps 144
.\fireworks_gpu.exe --fps 0 --mode random
.\fireworks_gpu.exe --seconds 35 --fps 60 --export captures/show1080.mp4
.\fireworks_gpu.exe --width 3840 --height 2160 --quality ultra --smoke-quality ultra --fps 60 --seconds 35 --codec h265 --export captures/show4k.mp4
```

这些是可用模式，不是帧率保证。物理固定120Hz、历史轨迹采样60Hz；60/120/144显示帧率下物理缓冲状态一致。120FPS视频逐帧原生渲染，未插帧。H.264/H.265 CRF17、medium、AAC320k、48kHz立体声。离线时间轴、音效传播延迟、随机种子一致。--start 可固定步长预热后只导出关键片段。work/exports 保留编码中间视频与WAV。

4K HEVC 在本机内存紧张时使用无损PNG逐帧缓存：完成GPU渲染并释放OpenGL资源后，再启动x265编码。画面仍是原生4K/60或120帧；仅编码前瞻减少到4帧。PNG保留在 work/exports 下的独立目录，长视频可能占用数GB磁盘。烟雾缓冲默认上限2073600像素，因此4K时烟雾最多1920×1080；烟花、星空、月亮和最终输出仍为3840×2160。可提高 smoke_max_buffer_pixels，但本机未通过全分辨率4K烟雾与并行HEVC编码的内存测试。

## 本轮升级

详细配置、修改文件、测试结果和限制见 NIGHT_VOLUME.md。历史说明 AUDIO_OPENING.md 记录上一轮已完成人工试听的音频替换；UPGRADE.md 是早期历史记录，当前功能以本文件为准。

- 星空旧问题：90颗星主要不足1.2像素且能量很低，8位缓存后又经曝光；实际最亮星点34/255。现在200颗、0.8–2.5像素、独立亮度标定、RGBA16F线性缓存。星星位置固定，只有极轻微闪烁。
- NASA LRO 2048×1024月面反照率影像，固定球面采样出满月，约画面高度7%；位置、尺寸、亮度、微弱光晕可配置。来源和公有领域说明见 assets/sky/SOURCES.txt。它是基于实测地图的静态月面重建，不是单张满月照片。
- 夜空先进入HDR场景，再合成烟雾与烟花；最终色调映射没有星空覆盖层。烟雾可以遮挡月亮和星星。
- 已删除爱心类型、曲线模块、专属调色板、配置和测试场景。普通70%、天女散花30%。普通多色分配与GPU物理保留。
- 已有随机事件调度继续使用原开场间隔0.15–0.65秒、正常0.4–1.2秒、飞行0.8–1.8秒。发射时间随机数独立于空间/类型随机数，避免删除形状时改变释放密度。预算不足推迟单个事件，不集中补发。
- 烟雾由三维多尺度体积单元组成，程序化3D fBm/Worley/domain warp密度和连续湍流；椭球边界求交后进行16至所选上限的步进，Beer-Lambert透射、空间变化的动态照明、内部自阴影近似。灰白材质由周围火光照亮，残留烟雾可被后续烟花重新照亮。
- 独立烟雾FBO，24层累计光学深度供火星与拖尾按实际距离采样；前景火星和烟后火星不再无条件同亮。烟雾上采样以光学深度矩作为双边引导。RGBA16F、4×MSAA粒子、四级Bloom、ACES与Gamma保留。
- 烟团不因渲染LOD或新爆炸而被突然删除；池满时保留已有烟团、记录拒绝的新单元。发射预算先限流。体积步进按密度、弦长和屏幕覆盖自适应，最多8组聚合火光，每条视线缓存3处带阴影照明，避免逐密度样本遍历所有光源。

## 常用配置

config.json 为平铺配置，启动时读取：

| 参数 | 默认 | 含义 |
|---|---:|---|
| star_count / star_seed | 200 / 9017 | 固定星图 |
| star_size_min / star_size_max | 0.8 / 2.5 | 1080P像素直径，随输出高度同比缩放 |
| star_brightness_multiplier | 1.25 | 星点独立亮度 |
| sky_top_rgb / sky_bottom_rgb | 0,0,3 / 3,5,12 | 最终显示色彩标定 |
| moon_position | 0.85,0.15 | 从左、从上归一化坐标 |
| moon_size_ratio / moon_brightness | 0.07 / 0.70 | 直径占高度、纹理亮度 |
| moon_glow_strength | 0.008 | 克制的边缘光晕 |
| smoke / sky_enabled / moon_enabled | true | 独立开关；--no-smoke、--no-sky可覆盖 |
| smoke_density / smoke_core_density | 0.8 / 1.6 | 全局密度、中心密度倍率 |
| smoke_initial_radius / smoke_expansion_speed | 2.2 / 0.8 | 世界空间半径、扩散速度倍率 |
| smoke_lifetime_min / max | 6 / 10秒 | 大烟团寿命；子爆炸乘0.65 |
| smoke_buoyancy / smoke_wind | 0.32 / 0.16,0,0.035 | 浮力与微弱风 |
| smoke_turbulence_strength / noise_scale | 0.18 / 1.35 | 连续速度扰动、密度噪声尺度 |
| smoke_extinction / scattering | 0.55 / 0.85 | 消光与散射倍率 |
| smoke_self_shadow_strength / light_intensity | 0.8 / 0.65 | 内阴影、火光照明强度 |
| smoke_max_units | 192 | 预分配池，支持8–256 |
| smoke_render_scale | low 0.25，其余0.5/0.5/1 | 只缩放烟雾，不缩放烟花 |
| smoke_raymarch_steps | 20 / 36 / 48 / 80 | 各烟雾画质步数上限 |
| smoke_max_buffer_pixels | 2073600 | 只限制烟雾MRT缓冲像素数，不降低烟花输出分辨率 |
| secondary_burst_smoke_scale | 0.8 | 子爆炸半径额外倍率 |
| secondary_bursts / max_pending_bursts | 6 / 64 | 子爆炸数及事件池上限 |

发射密度、升空时间、最大在途事件数、粒子与烟雾预算延续上一轮配置。颜色仍来自协调调色板、速度层与方向簇，不是随机RGB。

## 音频

只从 assets/audio/library.json 的11条SHA256白名单加载真实录音。当前录音库经上一轮人工试听确认“未听到人声”；本轮保持音频模块、所有白名单录音及manifest字节不变。早期含人声混录已移出活动资源目录，不会被通配扫描重新加载。来源和许可见 assets/audio/LICENSES.md。

保留距离/343m/s传播延迟、距离衰减、等功率声像、随机录音和轻微变调、实时软限幅、离线峰值保护。Pygame块混音和设备缓冲存在延迟，不能声称样本级实时同步。导出以同一事件时间轴合成。

## 复现检查

```powershell
python tests/opening_schedule.py
python tests/incremental.py
python tests/validate.py
python tests/audio_channels.py
.\fireworks_gpu.exe --script tests/volume_depth.py
python tests/volume_benchmark.py after
.\fireworks_gpu.exe --scenario night --seconds 1 --fixed --screenshots
.\fireworks_gpu.exe --scenario smoke --seconds 8 --fixed --screenshots
.\fireworks_gpu.exe --scenario cascade --seconds 8 --fixed --screenshots
.\fireworks_gpu.exe --scenario relight --seconds 10 --fixed --screenshots
```

实际图像在 captures/，性能、发射/爆炸/音效事件在 reports/。实时FPS和离线吞吐分开报告。没有把当前烟雾称为完整流体模拟或多次散射路径追踪：烟团交叠照明仍使用排序近似，24层深度有离散误差；粗照明缓存也会平滑小尺度阴影。具体已测与未测内容见本轮验收报告。
