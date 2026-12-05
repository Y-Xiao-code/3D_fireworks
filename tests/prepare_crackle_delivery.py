"""Package measured evidence and source; exclude vendor, secrets and frame spools."""
import sys,json,shutil,zipfile,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def read(name):return json.loads((root/'reports'/name).read_text('utf8'))
before=read('night_volume_crackle_before_replay.json');after=read('night_volume_crackle_after_final_1080.json');checks=read('crackle_output_checks_1920.json');gpu=read('crackle_gpu_checks.json');cloud=read('cloud_checks.json');depth=read('volume_depth_checks.json')
assert before['resolution']==after['resolution']==[1920,1080]
images={
 'Before_Secondary_3.7s.png':'captures/crackle_before1080/cascade_secondary.png',
 'Before_Secondary_4.6s.png':'captures/crackle_before1080/cascade_tertiary.png',
 'After_Crackle_3.7s.png':'captures/crackle_final1080/crackle_early.png',
 'After_Crackle_4.5s.png':'captures/crackle_final1080/crackle_dense.png',
 'After_Crackle_5.3s.png':'captures/crackle_final1080/crackle_falling.png',
 'After_Crackle_7s.png':'captures/crackle_final1080/crackle_faded.png',
 'After_Show_8s.png':'captures/crackle_show1080/opening_08s.png',
 'After_Show_15s.png':'captures/crackle_show1080/mixed.png',
 'After_Show_28.8s.png':'captures/crackle_show1080/mixed_climax.png',
 'Night_No_Fireworks.png':'captures/night_volume/night.png',
 'Smoke_Occlusion_Control.png':'captures/night_volume/moon_occluded.png'}
for name,source in images.items():shutil.copy2(root/source,out/name)
shutil.copy2(root/'work/exports/Crackling_Single_1080p60.wav',out/'Real_Crackling_Audio_8s.wav')
evidence=out/'evidence';evidence.mkdir(exist_ok=True)
reports=['crackle_gpu_checks.json','crackle_flash_pixels.json','determinism.json','preserved_fireworks.json','opening_schedule_checks.json','cloud_motion_checks.json','cloud_checks.json','volume_depth_checks.json','crackle_output_checks_1920.json','crackle_output_checks_960.json','night_volume_crackle_before_replay.json','night_volume_crackle_before_replay_events.json','night_volume_crackle_after_final_1080.json','night_volume_crackle_after_final_1080_events.json','night_volume_crackle_before_540.json','night_volume_crackle_after_final_540.json']
for stem in ('crackle_1920x1080_high_60fps_export_smoke1','mixed_1920x1080_high_60fps_export_smoke1'):reports.extend((stem+'.json',stem+'_events.json'))
for media in ('Before_Secondary_Spheres_1080p60','Crackling_Single_1080p60','Crackling_Show_1080p60'):reports.append('media_'+media+'.json')
for name in reports:shutil.copy2(root/'reports'/name,evidence/name)
logs=['crackle_before_final1080.log','crackle_after_final1080.log','crackle_gpu_final.log','crackle_flash_pixels.log','crackle_audio_channels.log','crackle_determinism_final.log','crackle_cloud1080_final.log','crackle_depth1080_final.log','crackle_export1080_final.log','crackle_show1080_final.log','crackle_before1080_final.log','crackle_export1080.log','crackle_cloud_checks.log','night_volume_crackle_before_replay.log']
for name in logs:
    if (root/'work'/name).exists():shutil.copy2(root/'work'/name,evidence/name)
old=root/'work/crackle-before';changed=[]
for prefix in ('fireworks','shaders'):
    for p in (root/prefix).rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts:continue
        previous=old/p.relative_to(root)
        if not previous.exists() or previous.read_bytes()!=p.read_bytes():changed.append(p.relative_to(root).as_posix())
changed+=['main.py','config.json','README.md','CRACKLING.md','assets/audio/LICENSES.md']
changed+=['tests/'+name+'.py' for name in ('check_video','incremental','opening_actual','opening_schedule','preserved_fireworks','validate','volume_baseline_replay','volume_benchmark','volume_benchmark_child','volume_depth','cloud_checks','cloud_motion_checks','crackle_before_video','crackle_flash_render','crackle_gpu','crackle_outputs','nvml_monitor','prepare_crackle_delivery','reencode_crackle_spool')]
(out/'CHANGED_FILES.txt').write_text('\n'.join(sorted(set(changed)))+'\n\n测试与采样脚本见源码包 tests/；原始WAV和library.json未替换。\n','utf8')
def row(label,key,digits=2):return f'| {label} | {before[key]:.{digits}f} | {after[key]:.{digits}f} |'
rows=[row('平均交付 FPS','average_fps'),row('1% Low FPS','one_percent_low_fps'),row('CPU 模拟 ms','cpu_simulation_ms'),row('CPU 模拟+提交 ms','cpu_frame_submit_ms'),row('GPU 渲染阶段 ms','gpu_render_ms'),row('背景云 GPU ms','cloud_gpu_ms'),row('整卡采样显存峰值 MiB','device_memory_peak_MiB'),row('主池采样活跃峰值','peak_sampled_particles',0)]
summary=f'''# 火星末端噼啪爆裂：实测交付

2026-12-05。现有工程 E:\\3D_fireworks 已直接增量修改。已移除旧完整子烟花球生成器，改为母火星运动末端的局部微闪光与短寿命碎屑；普通主烟花、多色分配、固定相机及既有释放节奏保留。

## 实际视频与截图

| 素材 | 规格与用途 |
|---|---|
| [修改前](Before_Secondary_Spheres_1080p60.mp4) | 1920×1080，60FPS，8秒/480帧；保存的修改前源代码重新实际运行 |
| [修改后单束](Crackling_Single_1080p60.mp4) | 1920×1080，60FPS，8秒/480帧 |
| [修改后完整表演](Crackling_Show_1080p60.mp4) | 1920×1080，60FPS，35秒/2100帧 |
| [真实音轨试听](Real_Crackling_Audio_8s.wav) | 实际单束导出音轨，PCM16/48kHz立体声，包含升空、主爆炸及噼啪声 |
| [同一3.7秒修改前截图](Before_Secondary_3.7s.png) / [修改后](After_Crackle_3.7s.png) | 两版独立运行的原始GPU截图 |
| [微爆裂密集阶段](After_Crackle_4.5s.png) / [下坠](After_Crackle_5.3s.png) / [消散](After_Crackle_7s.png) | 主烟花末端局部闪光，不是完整子球 |
| [完整表演8秒](After_Show_8s.png) / [15秒](After_Show_15s.png) / [28.8秒](After_Show_28.8s.png) | 实际演出截图 |
| [纯夜空](Night_No_Fireworks.png) / [烟雾遮挡控制实验](Smoke_Occlusion_Control.png) | 后者为人工放置测试体积，不能作为正常演出构图 |

全部最终1080P视频已实际解码检查帧数，H.264/60FPS、48kHz立体声AAC。无插帧、无放大；截图无AI生成或修饰。目录中的540P媒体是内存压力期间的辅助运行证据，不冒充1080P。编码缓存的-shortest曾截短首份540P整场视频，已修复并从原2100张帧重新编码；最终1080P产物也通过完整解码。

## 核心检查

- 单束：{checks['scenes']['crackle']['micro_events']}次微爆裂、{checks['scenes']['crackle']['debris_emitted']}颗短寿命碎屑、{checks['scenes']['crackle']['audio_windows']}个聚合噼啪音频窗口；旧式子球0个。
- 35秒整场：{checks['scenes']['mixed']['bursts']}次独立主烟花、{checks['scenes']['mixed']['micro_events']}次微爆裂、{checks['scenes']['mixed']['debris_emitted']}颗碎屑、{checks['scenes']['mixed']['audio_windows']}个音频窗口；旧式子球0个，母事件预算拒绝0。
- 逐GPU步检测：87次受测闪光及全部碎屑出生XYZ与同一步母火星XYZ逐位相等；继承18%母速度。实测局部自身扩散半径最大{gpu['normal']['max_local_radius_world']:.3f}世界单位；不含共同的惯性平移。无递归，全部按寿命消失，饱和池上限及过期复用检查通过。
- 真实核心Shader像素读回：60/120/144Hz分别有3/7/8个可见闪光帧，随后归零。三种呈现频率的主状态及微爆裂状态SHA256一致。此项不是120/144FPS性能测试。
- 减少碎屑测试：1207→743颗，87次闪光及母粒子状态完全保留。默认微池+前一位置缓冲4,096,000字节。
- 五种普通主烟花生成数组和调色板与本轮修改前一致，Bloom核保留；随机错峰、最低间隔、预算推迟与不集中补发检查通过。
- 11份原始录音SHA256白名单核验通过；微爆裂使用其中真实crackle录音的16个不同180ms瞬态片段，绝非小音量主爆炸或合成声音。时间、位置、距离/343传播延迟及来源采样索引逐事件核对通过。单束/整场PCM峰值{checks['scenes']['crackle']['pcm_peak']:.3f}/{checks['scenes']['mixed']['pcm_peak']:.3f}，无PCM削波；SDL单/双/4/6声道数组播放回归通过。
- 1080P月盘内强制星点完全被遮挡；云层alpha>0.01覆盖{cloud['coverage_alpha_above_001']*100:.2f}%，30秒形态连续变化，重播保留云时钟。世界空间月光散射、局部自阴影、距离衰减火光及深度引导上采样已实现；不含多次散射或时域累积。
- 1080P深度控制实验：烟雾后月亮/星点亮度比约{depth['moon_transmitted_mean_ratio']:.3f}/{depth['star_transmitted_patch_ratio']:.3f}；前景火星比{depth['foreground_core_ratio']:.3f}，后方火星比{depth['rear_core_ratio']:.3f}。移除遮挡后背景逐像素恢复；6秒残烟能被后续光源重新照亮。

## 修改前后实时性能

GTX1660 Ti、OpenGL4.3、1920×1080、high、高烟雾、60FPS上限、相同种子2027及15秒mixed。两版顺序独立运行，没有并发另一测试实例。去除最初20帧；1% Low按最慢约1%帧平均时间倒数计算。

| 指标 | 修改前 | 修改后 |
|---|---:|---:|
'''+ '\n'.join(rows)+f'''

GPU渲染阶段不包含物理Compute；新增微粒更新另测平均{after['micro_update_gpu_ms']:.3f}ms/120Hz模拟步，微光源聚合{after['micro_light_gpu_ms']:.3f}ms/显示帧。不要把渲染查询当作包含全部物理的GPU总帧时间。NVML以0.75秒采样，显存是整卡占用而非进程专属值。

修改前/后前10秒实际发射23/24束、前15秒30/32束。旧子球和载体删除后预算压力不同，因此负载并非逐粒子相同；1% Low差异也可能受系统负载影响，不宜归因于单项优化。平均接近60不等于持续锁60；尚未验收实时120/144FPS及本轮4K输出。

## 限制与已保留失败记录

开始测试时系统提交内存接近耗尽，曾出现456KB音频数组分配失败、GL着色器内部分配失败和帧缓冲附件分配失败。没有降低默认1920×1080画质或修改系统分页设置，也没有关闭用户应用。可用提交内存恢复到约1GB后，最终1080P实时对照、单束及整场导出均成功。对应尝试日志在evidence/。

本轮没有找到可读取的参考视频附件，未做对片匹配；不能宣称达到专业摄影或电影CG真实度。整场原有高密度开场仍有多束拖尾重叠，未为本轮微爆裂降低释放频率。截图内新升空主烟花的早期小球形展开，各自有主事件与火箭，不是旧子烟花。体积光照仍有空间聚合、光学深度离散和单次散射近似。

原始11段声音曾经用户试听确认“未听到人声”，本轮未引入新录音或人群轨；新的瞬态片段混音尚未单独经用户试听。自动来源/峰值检查不替代主观听觉判断。100ms空间聚合存在约半窗口时间近似，SDL另有设备延迟，不能称逐火星采样级实时同步。

默认运行方式：在E:\\3D_fireworks执行`.\\fireworks_gpu.exe --quality high --fps 60`。单束观察增加`--scenario crackle --seconds 8`。源码包不含vendor，当前机器继续使用原依赖；其他机器按requirements.txt安装，并配置高性能GPU。微池、碎屑数、比例、音频窗口等参数见config.json及CRACKLING.md。

修改文件清单见[CHANGED_FILES.txt](CHANGED_FILES.txt)，原始JSON及日志见evidence/。更完整的源码、Shader、白名单录音、月面来源及复现测试见[源码包](Fireworks_Crackling_Source.zip)。
'''
(out/'RESULTS.md').write_text(summary,'utf8')
source_files=[]
for name in ('main.py','config.json','README.md','CRACKLING.md','NIGHT_VOLUME.md','AUDIO_OPENING.md','UPGRADE.md','requirements.txt','run_high.bat','fireworks_gpu.exe','gpu_launcher.c','.gitignore','.gitattributes'):
    if (root/name).is_file():source_files.append(root/name)
for folder in ('fireworks','shaders','tests','assets/sky','assets/generated'):
    source_files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
manifest=json.loads((root/'assets/audio/library.json').read_text('utf8'));source_files.extend(root/'assets/audio'/e['file'] for e in manifest['entries']);source_files.extend((root/'assets/audio/library.json',root/'assets/audio/LICENSES.md'))
for folder in ('work/crackle-before','work/cloud-before','work/night-volume-before'):
    source_files.extend(p for p in (root/folder).rglob('*') if p.is_file() and 'reports' not in p.parts and '__pycache__' not in p.parts and p.suffix in ('.py','.json','.vert','.frag','.comp','.glsl'))
with zipfile.ZipFile(out/'Fireworks_Crackling_Source.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(set(source_files)):z.write(p,'3D_fireworks/'+p.relative_to(root).as_posix())
with zipfile.ZipFile(out/'Fireworks_Crackling_Source.zip') as z:assert z.testzip() is None
sha={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file() and p.suffix in ('.zip','.mp4','.png','.wav')}
(out/'SHA256.json').write_text(json.dumps(sha,indent=2),'utf8');print('Packaged source and verified evidence:',out,flush=True)
