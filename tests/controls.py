import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import main,pygame
sys.argv=['main.py','--fixed','--seconds','3.4','--scenario','single','--quality','low','--width','960','--height','540']
app=main.App(main.parse())
for key in (pygame.K_p,pygame.K_p,pygame.K_m,pygame.K_m,pygame.K_F1,pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_r,pygame.K_SPACE,pygame.K_F11,pygame.K_F11):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=key));app.input();print('key OK',pygame.key.name(key),flush=True)
app.run();print('PASS controls and GL rendering after quality/fullscreen switches')
