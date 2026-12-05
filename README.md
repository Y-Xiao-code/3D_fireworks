# Black Sky · 真实3D烟花

固定透视相机、深黑夜空、稀疏星光和真实月面纹理。普通多彩烟花与噼啪爆裂型烟花随机错峰升空；保留真实录音、连续三维拖尾、HDR、Bloom和原生逐帧导出。无爱心、牡丹、文字、建筑、地面、水面或音乐。默认没有画面UI。

## 启动

本机直接双击 run_high.bat，或：

```powershell
cd E:\3D_fireworks
.\fireworks_gpu.exe --quality high --fps 60
```

现有 vendor 已安装 Python 3.13 Windows 依赖。启动器请求 NVIDIA Optimus 高性能显卡；本机普通 Python 曾选中 Intel UHD，专用启动器实测使用 GTX 1660 Ti。启动器绑定本机 Python DLL，其他机器需按 gpu_launcher.c 调整路径重新编译，或安装 requirements.txt 并把 Python 指定为高性能显卡后运行 python main.py。需要 OpenGL 4.3、Compute Shader、至少11个SSBO绑定点、8个颜色附件、16个片段纹理单元。当前 Windows/NVIDIA 环境已运行验证，没有验证其他操作系统或只有8个SSBO绑定点的最低规格GL4.3实现。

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

本轮扩大局部爆裂、独立月晕、云层避让和动态星光见 SKY_DETAILS.md。CRACKLING.md 记录基础机制，部分尺寸和池容量已在本轮升级。NIGHT_VOLUME.md、AUDIO_OPENING.md、UPGRADE.md 是历史记录，当前功能以本文件和 SKY_DETAILS.md 为准。

- 星空为220颗固定位置星点，保留既有直径分布。星点每帧批量绘制，额外静态GPU属性提供独立周期、相位、幅度和连续噪声，普通星点有清晰且不规则的亮度变化；没有星点位移或尺寸动画。背景与月盘仍使用RGBA16F缓存。
- NASA LRO 2048×1024月面反照率影像，固定球面采样出满月，约画面高度7%；位置、尺寸、亮度、微弱光晕可配置。来源和公有领域说明见 assets/sky/SOURCES.txt。它是基于实测地图的静态月面重建，不是单张满月照片。
- 夜空先进入HDR场景，再合成烟雾与烟花；最终色调映射没有星空覆盖层。烟雾可以遮挡月亮和星星。
- 已删除爱心类型、曲线模块、专属调色板、配置和测试场景。普通70%、噼啪爆裂30%。旧天女散花完整子烟花生成器已停用，概率转移给 crackling，发射密度不变。普通多色分配与GPU物理保留。
- 已有随机事件调度继续使用原开场间隔0.15–0.65秒、正常0.4–1.2秒、飞行0.8–1.8秒。发射时间随机数独立于空间/类型随机数，避免删除形状时改变释放密度。预算不足推迟单个事件，不集中补发。
- 烟雾由三维多尺度体积单元组成，程序化3D fBm/Worley/domain warp密度和连续湍流；椭球边界求交后进行16至所选上限的步进，Beer-Lambert透射、空间变化的动态照明、内部自阴影近似。灰白材质由周围火光照亮，残留烟雾可被后续烟花重新照亮。
- 独立烟雾FBO，24层累计光学深度供火星与拖尾按实际距离采样；前景火星和烟后火星不再无条件同亮。烟雾上采样以光学深度矩作为双边引导。RGBA16F、4×MSAA粒子、四级Bloom、ACES与Gamma保留。
- 烟团不因渲染LOD或新爆炸而被突然删除；池满时保留已有烟团、记录拒绝的新单元。发射预算先限流。体积步进按密度、弦长和屏幕覆盖自适应，最多8组聚合火光，每条视线缓存3处带阴影照明，避免逐密度样本遍历所有光源。

## 常用配置

config.json 为平铺配置，启动时读取：

| 参数 | 默认 | 含义 |
|---|---:|---|
| star_count / star_seed | 220 / 9017 | 固定星图 |
| star_size_min / star_size_max | 0.8 / 3.0 | 1080P像素直径，随输出高度同比缩放 |
| star_brightness_multiplier | 1.25 | 星点独立亮度 |
| sky_top_rgb / sky_bottom_rgb | 0,0,3 / 3,5,12 | 最终显示色彩标定 |
| moon_position | 0.85,0.18 | 从左、从上归一化坐标 |
| moon_size_ratio / moon_brightness | 0.07 / 0.70 | 直径占高度、纹理亮度 |
| moon_glow_strength / moon_glow_radius_ratio | 0.135 / 2.8 | 独立三层月晕，保持月面细节 |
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
| crackle_parent_fraction | 0.55 | 噼啪型主火星中具备爆裂能力的比例 |
| crackle_group_budget / crackle_fragments | 2048 / 24 | 母火星事件组上限、普通碎屑数量基准；强爆裂可达64 |
| crackle_strength / crackle_audio_window | 1 / 0.1秒 | 微爆裂亮度、双声区音效聚合窗口 |

发射密度、升空时间、最大在途事件数、粒子与烟雾预算延续上一轮配置。颜色仍来自协调调色板、速度层与方向簇，不是随机RGB。

## 音频

只从 assets/audio/library.json 的11条SHA256白名单加载真实录音。当前录音库经上一轮人工试听确认“未听到人声”；本轮不替换原始WAV，新增从两条已审核真实噼啪录音中提取16个不同瞬态片段，并保留来源文件、起始采样和长度记录。没有使用合成噪声或大型爆炸录音冒充噼啪声。早期含人声混录不会被通配扫描重新加载。来源和许可见 assets/audio/LICENSES.md。本轮新混音尚未经用户试听确认。

保留距离/343m/s传播延迟、距离衰减、等功率声像、随机录音和轻微变调、实时软限幅、离线峰值保护。Pygame块混音和设备缓冲存在延迟，不能声称样本级实时同步。导出以同一事件时间轴合成。

## 本轮月亮、运动与背景云层

月盘按实际像素半径遮挡星点，支持不同画面宽高比。月亮位置、纹理与尺寸保留，moon_glow_enabled默认true，moon_glow_radius_ratio默认2.8；修改背景配置后重启或重建渲染器。月盘/梯度/月晕缓存，星点每帧独立绘制。

config.json 中 launch_speed_multiplier=0.8 将飞行时间延长25%，重新解算初速度保持目标高度；burst_speed_multiplier=0.85、particle_lifetime_multiplier=1.25、particle_drag_multiplier=0.8、gravity_multiplier=0.65 联合调整绽放与下坠。发射间隔未修改。微爆裂在母粒子寿命40%～95%间按GPU模拟时间触发，音频仍根据真实事件及声音传播延迟调度，不改变录音播放速度来实现视觉减速。

独立 NightCloudRenderer 使用共享预生成3D噪声和体积光线步进，不使用爆炸烟雾事件池。云层在月亮和星点前做预乘透射合成。默认4个扁平不规则远景体积、cloud_altitude=72、cloud_thickness=8、cloud_density=0.24、cloud_wind_speed=0.12；cloud_render_scale=0.25、cloud_raymarch_steps=40。cloud_enabled=false 可关闭。新增 cloud_coverage=0.14 控制云体横向范围（不是严格屏幕覆盖承诺），960×540实测 alpha>0.01 覆盖约10.6%。支持 cloud_noise_scale、cloud_noise_octaves（预生成1～4尺度混合）、cloud_self_shadow_strength、cloud_scattering_strength、moon_cloud_scattering_strength。云层独立模拟时钟跨表演重置保留，不降低烟花整体分辨率。

云层现在按世界空间月光方向计算单次散射近似，以3个密度探针估算光路自阴影，并接受距离衰减的烟花火光和微闪光。上采样使用体积光学深度矩作双边引导。没有多次散射或时域累积；未完成本轮4K验收，不能称为摄影级云层。测试入口为 tests/cloud_checks.py、tests/cloud_motion_checks.py。

## 启动内存错误修复

三维噪声改为逐切片生成，保留原来的随机种子、算法和最终64³ RGBA8纹理。修复原先整块坐标运算隐式升为float64导致的启动内存峰值。预生成资源 assets/generated/volume_noise_v1_64_411.npy 约1MiB；后续通过只读内存映射直接上传GPU，不再复制为bytes。缓存缺失或损坏会用低内存算法重新生成，缓存目录不可写也可使用生成结果继续启动。CPU噪声加载移至HDR/烟雾帧缓冲分配之前，GPU创建顺序保持原有顺序。噪声GPU纹理由当前上下文共享，重播时复用，退出时释放。

tests/noise_memory.py 检查新旧纹理逐字节相同、不同种子/尺寸、损坏缓存和不可写路径。缓存是程序化三维密度资源，不是静态烟雾背景图。此修复不改变运动参数、烟雾质量、画面分辨率、音效或发射密度。

## 复现检查

```powershell
python tests/opening_schedule.py
python tests/incremental.py
python tests/validate.py
python tests/audio_channels.py
.\fireworks_gpu.exe --script tests/crackle_gpu.py
.\fireworks_gpu.exe --script tests/crackle_flash_render.py
.\fireworks_gpu.exe --script tests/volume_depth.py
python tests/volume_benchmark.py after
.\fireworks_gpu.exe --scenario night --seconds 1 --fixed --screenshots
.\fireworks_gpu.exe --scenario smoke --seconds 8 --fixed --screenshots
.\fireworks_gpu.exe --scenario crackle --seconds 8 --fixed --screenshots
.\fireworks_gpu.exe --scenario relight --seconds 10 --fixed --screenshots
```

实际图像在 captures/，性能、发射/爆炸/音效事件在 reports/。实时FPS和离线吞吐分开报告。没有把当前烟雾称为完整流体模拟或多次散射路径追踪：烟团交叠照明仍使用排序近似，24层深度有离散误差；粗照明缓存也会平滑小尺度阴影。具体已测与未测内容见本轮验收报告。
