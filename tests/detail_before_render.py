"""Render the saved pre-upgrade source with the same seed, camera and output size."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];destination=sys.argv[1];scenario=sys.argv[2];seconds=sys.argv[3]
sys.path[:0]=[str(root/'work/sky-detail-before'),str(root/'vendor')];os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ['FIREWORKS_SPOOL_FRAMES']='1'
import main,fireworks.audio,fireworks.night_sky,numpy as np
fireworks.audio.ROOT=root;fireworks.night_sky.ROOT=root
sys.argv=['main.py','--scenario',scenario,'--seconds',seconds,'--fps','60','--export',destination,'--screenshots','--capture-dir',str(root/'captures'/('detail_before_'+scenario))]
app=main.App(main.parse());np.save(root/'reports/detail_star_baseline.npy',app.renderer.night_sky.stars);app.run()
