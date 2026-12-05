"""Same static star data as saved baseline; sky remains continuous across show reset."""
import sys,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import main,numpy as np,pygame
sys.argv=['main.py','--scenario','night','--fixed'];app=main.App(main.parse());r=app.renderer
baseline=np.load(root/'reports/detail_star_baseline.npy');assert np.array_equal(baseline,r.night_sky.stars);assert r.night_sky.buffer.read()==baseline.tobytes()
app.cloud_time=19.;r.clouds.time_override=19.;r.render([],19.);before=r.pixels();app.reset();app.renderer.clouds.time_override=app.cloud_time;app.renderer.render([],0.);after=app.renderer.pixels();assert before==after
result={'star_positions_sizes_base_colors_byte_identical_to_baseline':True,'star_count':len(baseline),'star_buffer_sha256':hashlib.sha256(baseline.tobytes()).hexdigest(),'sky_pixels_identical_at_same_continuous_clock_after_reset':True}
(root/'reports/detail_preserved.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result),flush=True);pygame.quit()
