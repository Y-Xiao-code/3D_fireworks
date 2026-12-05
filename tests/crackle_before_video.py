"""Render saved pre-change implementation, using current bounded encoder only."""
import os,sys,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[1];baseline=root/'work/crackle-before'
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ['FIREWORKS_SPOOL_FRAMES']='1'
sys.path[:0]=[str(baseline),str(root/'vendor')]
import main,fireworks.audio,fireworks.night_sky
fireworks.audio.ROOT=root;fireworks.night_sky.ROOT=root
spec=importlib.util.spec_from_file_location('fireworks.bounded_video',root/'fireworks/video.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);main.VideoExporter=module.VideoExporter
destination=sys.argv[1];width=int(sys.argv[2]) if len(sys.argv)>2 else 960;height=width*9//16
sys.argv=['main.py','--scenario','cascade','--seconds','8','--fps','60','--width',str(width),'--height',str(height),'--export',destination,'--screenshots','--capture-dir',str(root/f'captures/crackle_before{height}')]
app=main.App(main.parse());app.run()
