# 多色 / 三维烟雾 / 天女散花增量升级

此升级直接修改已有 E:\3D_fireworks 工程，原有八种烟花、固定相机、HDR/Bloom、真实录音、控制键和高分辨率离线导出保留。变更前的相关源码备份位于 work/incremental-backup/before-multicolor-smoke-cascade.zip。没有重新创建工程或移除既有功能。

## 同一束烟花的多色分配

fireworks/generator.py 中的 FireworkGenerator 提供五组协调 HDR 调色板，每组含银白核心和四种可辨色调。粒子先按速度排序划分内、中、外层，再按三维方向的投影角度形成空间色簇；边界窄区做混合过渡，少数粒子冷却时轻微转色。垂柳与瀑布仍保留金色倾向，但同一爆炸也有四种彩色色簇。颜色并非随机 RGB，也不是多束单色烟花拼合。冷却目标色额外存入 SSBO，不改动现有主状态和历史轨迹布局。

## 三维体积烟雾

FireworkSmokeSystem 使用预分配 NumPy 池，按 120Hz 更新 XYZ 位置、速度、各向异性半径、密度、浮力温度、湍流、扩散率和寿命。每次大爆炸默认 7 个体积单元，小爆炸 2 个。彩色星群的光源簇有三维速度，随粒子飞散和冷却动态照亮烟雾。

GPU 对每个体积单元进行视线/椭球求交，在程序化三维域扭曲 FBM 密度场中做积分。密度在体积内部沿深度变化，内外结构随时间演化；没有静态烟雾图片。它采用单次散射/吸收近似，而非昂贵的完整多次散射。独立半分辨率 RGBA16F 缓冲、远近排序和预乘透明混合将烟雾负担与烟花拖尾分离。开关烟雾均保留预分配烟雾纹理，因此设备显存差值可能很小。

## 天女散花事件池

FireworkType.CASCADING_BURST / MULTI_BURST、SecondaryBurstEvent、DelayedBurstParticle 和 CascadingBurstController 在 fireworks/cascade.py。默认每束总共 6 次子爆炸：4 个第一代延迟子簇，部分子簇再产生第三层爆裂，总数仍限制为 6（可配 3–8）。子事件独立保存 XYZ/速度/引信/代数/根事件 ID，采用与 GPU 星火相同的重力和阻力积分。子爆炸位置来自飞行结果，既不是固定屏幕偏移，也不是同一时刻触发。

每个子爆炸调用统一粒子池发射不同半径、色组和寿命的细火星，附带局部烟雾及短促真实录音。初爆还生成低速金色火星雨和可见延迟载体。事件池默认 64 项、同时最多 2 束天女散花，不会无限递归。

真实音效系统保留。爆炸录音按源片段轮换，避免相邻子爆炸重复同一源片段；小爆炸只裁剪/淡出已有真实录音并轻微变调，不生成电子爆炸。事件日志同时记录视觉触发时间、传播延迟后的声音时间、三维位置和录音索引。实时设备缓冲延迟仍存在。

## 配置

| config.json | 默认 | 含义 |
|---|---:|---|
| particle_density | 1.0 | 主/子爆炸总体粒子密度 |
| smoke | true | 体积烟雾开关 |
| smoke_quality | high | low/medium/high/ultra，6/8/12/20 步积分与独立数量 LOD |
| smoke_max_units | 96 | 体积单元池容量 |
| smoke_units_per_burst | 7 | 单个大型爆炸体积单元数量 |
| smoke_density | 0.65 | 体积消光密度系数 |
| smoke_render_scale | 0.5 | 烟雾内部纹理分辨率比例 |
| secondary_bursts | 6 | 每束子爆炸总数，运行时限制 3–8 |
| max_pending_bursts | 64 | 待触发事件容量 |
| max_cascades | 2 | 同时活跃天女散花根事件上限 |
| show_weights | .55/.30/.15 | 普通/天女散花/垂柳的可配置选择概率 |
| cascade_spacing | 3.0 | 编排中天女散花升空的最小时间间隔 |
| climax_cascade_probability | .45 | 手动高潮可选位置出现天女散花的概率 |

## 验收场景与复现

```powershell
cd E:\3D_fireworks
.\fireworks_gpu.exe --scenario color --seconds 6 --screenshots
.\fireworks_gpu.exe --scenario smoke --seconds 6 --screenshots
.\fireworks_gpu.exe --scenario cascade --seconds 8 --screenshots
.\fireworks_gpu.exe --scenario mixed --seconds 35 --screenshots
.\fireworks_gpu.exe --scenario mixed --no-smoke --seconds 35
.\fireworks_gpu.exe --scenario cascade --fixed --fps 60 --seconds 8 --export captures/cascade.mp4
python tests/incremental.py
python tests/validate.py
python tests/smoke_benchmark.py
```

--no-smoke 和 --smoke-quality 为新增开关，原有命令行与交互继续可用。--scenario color 强制红/金/蓝/紫组合；其他场景按协调调色板选择。截图中 cascade_primary/secondary/tertiary/rain 对应不同演变时刻；动态层次应以视频为准。

reports/*_events.json 保存实际初爆、子爆炸与音频事件记录。smoke_comparison.json 记录顺序开关烟雾的真实播放性能和 NVIDIA 设备显存采样；设备显存是整张显卡读数，非精确进程独占量。不要用带截图/视频编码的吞吐数据宣称实时帧率。

粒子数量统计改为跟踪池槽的出生时刻和寿命，避免每秒同步下载 GPU 整池。tests/gpu_counts.py 抽查六个时刻均与实际 GPU 活跃主粒子计数相同；靠近 float32 熄灭边界时允许极小差异。统计只包含主粒子池，未将稀疏余烬重复计入。该变更不影响物理或渲染结果。低密度下每个子爆炸仍保留至少 96 个主火星，以维持四种清晰色组；单次发射不超过半个主粒子池。
