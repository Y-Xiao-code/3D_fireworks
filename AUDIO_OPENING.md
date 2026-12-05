# 纯烟花录音与随机错峰开场增量修改

仅修改音频库/播放选择、发射事件控制及其 main.py 接线和配置。形状、材质、颜色分配、烟雾、星空、粒子物理和 GLSL 与上一交付源码逐文件比较一致。原音频/调度的备份位于 work/audio-opening-backup，不作为运行素材加载。

## 音频

没有独立欢呼轨道；问题来自旧街头烟花录音中的混入人声。旧 field_bang/field_crackle/field_decay 共 9 段及原始 Fireworks.ogg 已可恢复地移到 work/audio-opening-backup/retired，未通过整文件静音处理。旧版完整音视频历史文件不会被本次程序修改自动重写。

当前 assets/audio/library.json 是唯一播放白名单，包含 2 升空、5 爆炸、2 燃烧/噼啪、2 录制余响。每个 WAV 都有来源、裁剪时间、许可与 SHA256；不在清单内的 WAV 不会因目录扫描自动进入实时或导出混音。库中禁止旧 field_* 文件，修改过的资源校验不符时明确报错。

新素材选自 CC0 的实录近场/单发烟花及 USC/日落剪辑档案烟花元素，来源在 assets/audio/LICENSES.md。保留原频谱和瞬态，仅裁剪、有限增益和短首尾淡入淡出，没有用合成爆炸、合成回声或大幅去噪替代。公开预览本身是有损编码，转为 48kHz 不代表提高原带宽。

先进行了离线 YAMNet 事件分类筛查，再由用户试听全部 11 段、21.415 秒的串联文件，用户明确答复「未听到人声」。library.json 中记录此确认，限定于当前校验值匹配的录音；重新裁剪后若字节改变，prepare_clean_audio.py 不会沿用旧的人工确认。分类器仅用于内部 QA，不是新运行依赖，也不能单独证明完全无人声。

实时与离线使用同一已选样本事件时间轴，继续支持多源混合、声像、距离音量、距离/343m/s 延迟、录音轮换、轻微变调和限幅；保留之前的 1/2/4/6 输出通道适配。最终混音非静音、没有削波。

## 发射调度

根据用户澄清，优先采用 0.15–0.65 秒随机错峰，允许远超旧版开场的两倍。旧版前 10 秒只有 5 束；本轮实际为 22 束，不能将此描述为仅增加两倍。

不预生成整场发射列表，也不逐帧掷概率。控制器仅保留下一条待发事件：接纳发射后再采样下一次间隔，依据短连发/较长呼吸间隔混合分布选择，不循环固定数组。事件包含实际发射时间、三维起点、目标、初速度、飞行时长、类型、规模、协调调色板和声音事件。

初速度按目标与随机升空时间求解重力弹道，起点/终点及轻微侧向扰动各不相同；升空尾迹仍用原粒子材质和相同发射数量，以固定时间沿真实路径采样。普通烟花、爱心与天女散花可自然同时处在不同生命周期。

每显示帧最多接纳一束，实时另有最小墙钟间隔；离线按固定模拟时间，不绑定编码速度。一次长帧不会 while 循环补发过期列表。预算不足时保留待发事件，实际接纳后从当前时间重新计算下一次发射。不会清除正在绽放的烟花。

10 秒后用 2 秒渐进插值过渡至正常间隔；保留约 17–20 秒爱心段、20–24 秒瀑布/多层段、24–28 秒高潮倾向及最后消散段，具体时刻随机。原有随机模式、Space 手动高潮和 35 秒循环继续工作。

## 参数

| config.json | 默认 | 含义 |
|---|---|---|
| first_launch_delay | [0.1,0.3] | 首束模拟时间 |
| opening_seconds | 10 | 高密度开场时段 |
| opening_launch_interval | [0.15,0.65] | 候选错峰间隔 |
| opening_transition_seconds | 2 | 平滑过渡时长 |
| normal_launch_interval | [0.4,1.2] | 正常时段候选间隔 |
| flight_duration_range | [0.8,1.8] | 独立升空时长 |
| minimum_launch_gap | 0.15 | 最小接纳间隔 |
| burst_center_spacing | 17 | 相近爆炸时段的三维中心分散目标 |
| max_inflight_launches | 6 | 升空中的火箭上限 |
| launch_particle_budget | 17000 | 新事件粒子预算 |
| launch_particle_fraction | .75 | 相对于池容量的预算上限 |
| launch_smoke_budget | 60 | 年轻高密度烟雾单元预算 |
| launch_gpu_budget_ms | 未设 | 默认目标帧预算的 85%，可明确指定 |
| admission_first | true | 优先推迟发射，不调用原自适应降分辨率/拖尾降级分支 |

候选间隔不是硬性保证：高负载时实际间隔可以更长。粒子预算包括待发生子爆炸的保守预留，烟雾预算只统计年轻单元，避免旧的透明烟雾把新事件永久阻塞。admission_first=true 保持已有烟花的拖尾与渲染质量；关闭此项可恢复原自适应逻辑。

```powershell
cd E:\3D_fireworks
.\fireworks_gpu.exe --scenario mixed
.\fireworks_gpu.exe --scenario mixed --fixed --seconds 15 --export captures/opening.mp4
python tests/opening_schedule.py
python tests/opening_actual.py
python tests/audio_channels.py
```

开场演示和 CSV/JSON 前后记录、素材调整与性能结论见本次 Validation.md。实时/离线导出接口及 run_high.bat 启动方式不变。
