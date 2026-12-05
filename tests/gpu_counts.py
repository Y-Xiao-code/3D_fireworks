import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import main,numpy as np,pygame
sys.argv=['main.py','--scenario','cascade','--fixed','--width','960','--height','540'];app=main.App(main.parse())
for tick in range(720):
    app.step()
    if tick%120==119:
        q=np.frombuffer(app.engine.state.read(),dtype='f4').reshape(-1,16);actual=int(np.count_nonzero(q[:,3]<q[:,7]));estimate=app.engine.active();assert abs(actual-estimate)<=3,(tick,actual,estimate);print(tick+1,'actual',actual,'tracked',estimate,flush=True)
pygame.quit();print('PASS nonblocking lifetime statistics agree with actual GPU state within death-boundary tolerance')
