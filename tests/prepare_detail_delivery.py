"""Collect this incremental upgrade's measured evidence and reproducible source."""
import sys,json,shutil,zipfile,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
read=lambda name:json.loads((root/'reports'/name).read_text('utf8'))
before=read('night_volume_detail_before.json');after=read('night_volume_detail_after.json');micro=read('detail_micro_after.json');old=read('detail_micro_before.json');sky=read('detail_sky_checks.json');media=read('detail_output_checks.json')
baseline=root/'work/sky-detail-before'
unchanged=['fireworks/generator.py','fireworks/scheduler.py','fireworks/smoke.py','fireworks/audio.py','shaders/spark.frag','shaders/ribbon.vert','shaders/ribbon.frag','shaders/smoke.frag']
for name in unchanged:assert (root/name).read_bytes()==(baseline/name).read_bytes(),name
oldcfg=json.loads((baseline/'config.json').read_text('utf8'));cfg=json.loads((root/'config.json').read_text('utf8'))
allowed={'crackle_fragments','crackle_range_multiplier','crackle_velocity_inheritance','crackle_flash_gain','moon_glow_strength','moon_glow_radius_ratio','cloud_moon_avoidance_enabled','cloud_moon_protection_radius','star_twinkle','star_twinkle_strength','star_dynamic_brightness_scale'}
assert {k:v for k,v in cfg.items() if k not in allowed}=={k:v for k,v in oldcfg.items() if k not in allowed}
evidence=out/'evidence';evidence.mkdir(exist_ok=True)
reports=['night_volume_detail_before.json','night_volume_detail_before_events.json','night_volume_detail_after.json','night_volume_detail_after_events.json','detail_micro_before.json','detail_micro_after.json','detail_sky_checks.json','detail_cloud_layout.json','detail_preserved.json','detail_output_checks.json','determinism.json','crackle_flash_pixels.json','volume_depth_checks.json','preserved_fireworks.json','opening_schedule_checks.json']
for scene in ('crackle','night','mixed'):
    stem=f'{scene}_1920x1080_high_60fps_export_smoke1';reports.extend((stem+'.json',stem+'_events.json'))
for name in reports:shutil.copy2(root/'reports'/name,evidence/name)
names={'Before_Crackle_1080p60':8,'After_Crackle_1080p60':8,'Before_Night_1080p60':15,'After_Night_1080p60':15,'After_Show_1080p60':35}
for name,seconds in names.items():
    proof=read('media_'+name+'.json');assert proof['decoded_frames']==seconds*60;shutil.copy2(root/'reports'/('media_'+name+'.json'),evidence/('media_'+name+'.json'))
for path in (root/'work').glob('detail_*.log'):shutil.copy2(path,evidence/path.name)
images={'Before_Crackle_4.5s.png':'captures/detail_before_crackle/crackle_dense.png','After_Crackle_4.5s.png':'captures/detail_after_crackle/crackle_dense.png','After_Crackle_5.3s.png':'captures/detail_after_crackle/crackle_falling.png','Before_Night.png':'captures/detail_before_night/night.png','After_Night.png':'captures/detail_after_night/night.png','Moon_Glow_Off.png':'captures/detail_sky/moon_glow_off.png','Moon_Glow_On.png':'captures/detail_sky/moon_glow_on.png','Clouds_30s.png':'captures/detail_sky/night_30s.png','Clouds_45s.png':'captures/detail_sky/night_45s.png','After_Show_8s.png':'captures/detail_after_show/opening_08s.png','After_Show_28.8s.png':'captures/detail_after_show/mixed_climax.png'}
for name,path in images.items():shutil.copy2(root/path,out/name)
shutil.copy2(root/'SKY_DETAILS.md',out/'PARAMETERS.md')
changed=[]
for folder in ('fireworks','shaders'):
    for p in (root/folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and (not (baseline/p.relative_to(root)).is_file() or p.read_bytes()!=(baseline/p.relative_to(root)).read_bytes()):changed.append(p.relative_to(root).as_posix())
changed+=['main.py','config.json','README.md','CRACKLING.md','SKY_DETAILS.md']
changed+=['tests/'+name+'.py' for name in ('crackle_gpu','detail_before_render','detail_cloud_layout','detail_micro_probe','detail_outputs','detail_preserved','detail_sky_checks','prepare_detail_delivery','volume_baseline_replay','volume_benchmark')]
(out/'CHANGED_FILES.txt').write_text('\n'.join(sorted(changed))+'\n','utf8')
scope={'unchanged_modules':unchanged,'configuration_changes_limited_to':sorted(allowed)};(evidence/'detail_scope_checks.json').write_text(json.dumps(scope,indent=2),'utf8')
rows=[]
for label,key,decimals in [('平均FPS','average_fps',2),('1% Low FPS','one_percent_low_fps',2),('CPU模拟 ms','cpu_simulation_ms',2),('CPU模拟+提交 ms','cpu_frame_submit_ms',2),('GPU渲染阶段 ms','gpu_render_ms',2),('微粒更新 GPU ms/模拟步','micro_update_gpu_ms',3),('背景云 GPU ms','cloud_gpu_ms',3),('整卡采样显存峰值 MiB','device_memory_peak_MiB',2),('主池采样活跃峰值','peak_sampled_particles',0),('微池采样活跃峰值','micro_peak_sampled',0)]:rows.append(f'| {label} | {before[key]:.{decimals}f} | {after[key]:.{decimals}f} |')
result=f'''# 四项视觉细节优化：实测报告

2026-12-05，现有 E:\\3D_fireworks 增量修改。主烟花形状、颜色分配、运动速度、调度、音频录音与烟雾材质保留，未恢复完整子球形二次烟花。

## 原生1080P视频与实际截图

| 对照 | 修改前 | 修改后 |
|---|---|---|
| 单束粒子爆裂，8秒/480帧 | [视频](Before_Crackle_1080p60.mp4) / [4.5秒截图](Before_Crackle_4.5s.png) | [视频](After_Crackle_1080p60.mp4) / [4.5秒截图](After_Crackle_4.5s.png) |
| 纯夜空，15秒/900帧 | [视频](Before_Night_1080p60.mp4) / [截图](Before_Night.png) | [视频](After_Night_1080p60.mp4) / [截图](After_Night.png) |
| 完整烟花表演 | 本轮保留既有释放节奏 | [35秒/2100帧视频](After_Show_1080p60.mp4) / [8秒截图](After_Show_8s.png) / [28.8秒截图](After_Show_28.8s.png) |

五段视频均实际逐帧渲染并完整解码核对帧数，1920×1080、60FPS、H.264，48kHz立体声AAC；纯夜空没有新增声音。未插帧、未放大、未使用AI生成截图。修改前媒体来自本轮保存的原代码重新运行，相机、种子2027与主烟花参数相同。离线导出采用原生无损帧缓存，实际渲染/编码耗时超过视频时长，不能当作实时FPS。

## 1. 爆裂范围与数量

同种子87个配对GPU事件的普通局部半径中位倍率为{micro['paired_radius_multiplier_percentiles'][1]:.2f}；弱/强/稀有强事件分别约2.295/4.05/5.13倍。全部事件时间、出生XYZ及母火星最终状态与修改前一致。真实积分测得的最大局部位移由{old['normal']['max_gpu_local_radius_world']:.3f}增至{micro['normal']['max_gpu_local_radius_world']:.3f}世界单位；该测试相机中的最大投影半径由{old['normal']['max_gpu_projected_radius_1080p']:.2f}增至{micro['normal']['max_gpu_projected_radius_1080p']:.2f}像素。最大值来自较强事件，不代表每次爆裂大小。局部位移扣除了共同的继承惯性与重力，绝非放大光晕制造范围变化。

闪光核心尺寸保持0.095世界单位，材质峰值按母颜色峰值的2～4倍设置。弱/普通/强/稀有强碎屑分别16～20/18～30/32～48/48～64颗，寿命0.18～0.55秒，独立三维速度、拖曳与极短轨迹。双64槽碎屑银行避免0.32秒后的新事件抹掉旧碎屑；逐模拟步检查无提前覆盖、无递归，全部按寿命熄灭。有限组池复用检查通过。

高负载测试把碎屑由{micro['normal']['fragments']}降至{micro['reduced']['fragments']}，87个闪光、触发位置/时间、母状态和保留下来的碎屑半径不变；本组测试最大投影半径也保持{micro['reduced']['max_gpu_projected_radius_1080p']:.2f}像素。默认微池+历史位置缓冲21,135,360字节，未更改主粒子池或拖尾质量。

60/120/144Hz真实核心Shader像素检查分别观察到4/9/11帧闪光，随后熄灭；三种呈现频率的主/微粒子状态SHA256一致。这不是120/144FPS性能验收。

## 2. 最终画面的独立月晕

旧背景Pass实际执行，但显示目标强度0.045且衰减较窄，右侧云团还会进一步削弱月晕。现在由独立moon_glow.frag绘制三层平滑径向散射，强度0.135，外径为月盘2.8倍，按最终显示目标反推HDR输入。全局曝光和Bloom完全未调高。

关闭云层的完整HDR→ACES→Gamma输出中，[月晕开](Moon_Glow_On.png)/[关](Moon_Glow_Off.png)对照在月盘半径1.15～1.7倍环带产生8位显示值中位增量{sky['glow_annulus_median_display_gain_255']:.0f}/255；月盘内部0.95半径区域逐像素完全一致，保留原纹理、位置、大小和亮度。纯夜空和完整表演截图中均可查看正常曝光效果。建议原尺寸或全屏观看，播放器缩小会弱化细小星点和月晕。

## 3. 背景云层保护

先根据各云团深度处的月亮视线与椭球尺寸，连续弯曲云团风路径，使它们自然从月盘上下避开；再以宽平滑密度过渡作最终保护。默认保护半径3.2倍月盘，随光晕设置自动扩展。月亮未被移到云层最上方。

1080P连续真实时间运行{sky['wall_seconds']:.2f}秒，{sky['star_samples']}次读回采样覆盖0～60秒，月盘和主要月晕区域的背景云alpha均为0；云层仍覆盖约10%的画面。[30秒](Clouds_30s.png)/[45秒](Clouds_45s.png)截图保留自然薄云。另测试1920×1080、960×540、2560×1440目标尺寸下三种月亮位置/尺寸，云层Pass保护区域均无透射削弱。后两组为独立体积Pass参数测试，不能当作对应分辨率的整场FPS结果。

前景爆炸烟雾保留原深度关系；浓烟控制实验月盘亮度比约0.076、前景/烟后火星亮度比约0.918/0.015。月盘不会穿透前景浓烟。体积云仍为程序化单次散射近似，没有多次散射或时域累积。

## 4. 固定位置、独立星光

旧方式把星点烘焙进静态纹理再乘约1.8%的慢变化，部分亮星已接近显示钳制。新方式保留原220颗星点的全部位置、直径、基础颜色字节，新增静态GPU随机属性缓冲，每帧一次实例化绘制；用独立0.5～2.5秒周期、次频、连续时间噪声与少量短增强改变亮度，不改尺寸或位置。

60秒最终像素采样中，无遮挡普通星点的“峰谷差/平均亮度”中位数为{sky['ordinary_star_median_relative_span']*100:.1f}%，不同星点的平均绝对相关系数{sky['mean_abs_star_correlation']:.3f}，没有整片同步呼吸。原始星点VBO和随机属性在运行中不写入；与修改前位置/直径/基础颜色逐字节一致。重播前后在相同连续夜空时钟的像素完全一致，避免35秒重播时星光突跳。月盘仍逐片段遮星；真实背景云遮星控制实验星点对比度降至约{sky['background_cloud_star_contrast_ratio']:.3f}。

## 5. 实时性能回归

GTX1660 Ti、OpenGL4.3、high、高烟雾、1920×1080、60FPS上限，相同种子2027，顺序独立运行各15秒mixed，去前20帧。1% Low为最慢约1%帧平均时间倒数。

| 指标 | 修改前 | 修改后 |
|---|---:|---:|
'''+ '\n'.join(rows)+f'''

新星点GPU绘制阶段平均{after['star_draw_gpu_ms']:.4f}ms。GPU渲染阶段不含120Hz物理Compute；微更新另列每模拟步，不能把渲染查询当作全部GPU帧时间。NVML每0.75秒采样的是整卡占用，包含其他应用，不是本进程专属显存。两次测试实际前10秒均24束、前15秒均32束，事件数3173相同，碎屑数量是本轮有意增加的负载。单次数据表明60FPS目标下没有明显退化，不证明FPS提高或持续锁60。系统物理内存压力较大，1% Low也受系统负载影响；未验收本轮实时120/144FPS和4K整场输出。

## 6. 音轨与保留功能

沿用同一11份SHA256审核录音，没有新增合成声音、人群或音乐。强度等级通过实际GPU事件聚合能量调整现有噼啪声响度；传播延迟、声像、衰减与限幅保留。整场{media['mixed']['root_bursts']}束主烟花、{media['mixed']['micro_events']}次微爆裂、{media['mixed']['fragments']}颗累计碎屑、{media['mixed']['audio_windows']}个聚合音频窗口，旧式子球0，母事件预算拒绝0。最终PCM峰值{media['mixed']['pcm_peak']:.3f}，无PCM削波；音画事件时间/位置与距离延迟核对通过。原素材此前已人工试听无可闻人声，本轮未重新人工评判整场音色。

普通主烟花生成数组、调色板、发射间隔、运动速度和连续拖尾验证保留；音频、调度、烟雾和主燃烧片段Shader等8个文件与本轮修改前逐字节一致，配置差异仅限上述四项。表演仍保留原有高密度拖尾重叠，没有为本轮削减释放密度。真实摄影观感仍需结合视频人工评判，未宣称达到实拍或电影CG等价。

## 配置、源码与复现

[配置及技术说明](PARAMETERS.md)、[完整修改文件清单](CHANGED_FILES.txt)、[源码包](Fireworks_Sky_Details_Source.zip)。源码包含Python、Shader、配置、requirements、白名单真实录音、月面来源与复现测试，不含vendor、Git凭据或庞大帧缓存。实际JSON、采样数据和运行日志位于evidence/。

启动仍在E:\\3D_fireworks执行`.\\fireworks_gpu.exe --quality high --fps 60`。单束加`--scenario crackle --seconds 8`；纯夜空加`--scenario night`。tests/detail_sky_checks.py执行60秒真实时间验收，tests/crackle_gpu.py执行配对物理检查。镜头固定，没有新增装饰元素。
'''
(out/'RESULTS.md').write_text(result,'utf8')
files=[]
for name in ('main.py','config.json','README.md','SKY_DETAILS.md','CRACKLING.md','NIGHT_VOLUME.md','AUDIO_OPENING.md','UPGRADE.md','requirements.txt','run_high.bat','fireworks_gpu.exe','gpu_launcher.c','.gitignore','.gitattributes'):files.append(root/name)
for folder in ('fireworks','shaders','tests','assets/sky','assets/generated'):
    files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));files.extend(root/'assets/audio'/v['file'] for v in library['entries']);files.extend((root/'assets/audio/library.json',root/'assets/audio/LICENSES.md'))
for folder in ('work/sky-detail-before','work/crackle-before','work/cloud-before','work/night-volume-before'):
    files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'reports' not in p.parts and p.suffix in ('.py','.json','.vert','.frag','.comp','.glsl'))
with zipfile.ZipFile(out/'Fireworks_Sky_Details_Source.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(set(files)):z.write(p,'3D_fireworks/'+p.relative_to(root).as_posix())
with zipfile.ZipFile(out/'Fireworks_Sky_Details_Source.zip') as z:assert z.testzip() is None
sha={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file() and p.suffix in ('.mp4','.png','.zip')};(out/'SHA256.json').write_text(json.dumps(sha,indent=2),'utf8');print('Verified and packaged',out,flush=True)
