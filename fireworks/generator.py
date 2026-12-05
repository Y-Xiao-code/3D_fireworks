"""Coordinated shell colors: speed layers and continuous angular clusters."""
import numpy as np

# HDR chemistry-inspired hues, never random RGB. Each palette has white + four hues.
PALETTES={
    'red_gold_blue_violet':((4.4,3.9,3.2),(4.5,.13,.06),(4.8,2.45,.38),(.16,.68,4.2),(1.55,.18,3.6)),
    'gold_white_pink_violet':((4.2,3.9,3.5),(4.7,2.4,.45),(3.6,.42,1.25),(1.45,.22,3.7),(.2,1.8,3.7)),
    'blue_violet_green_silver':((3.7,3.9,4.2),(.13,.72,4.3),(1.55,.19,3.9),(.2,3.4,.5),(1.1,2.65,4.1)),
    'red_orange_gold_white':((4.4,4.,3.5),(4.6,.1,.04),(4.8,.85,.08),(4.7,2.5,.42),(3.,.3,1.8)),
    'pink_blue_violet_gold':((4.4,3.9,3.4),(3.8,.38,1.35),(.17,1.,4.2),(1.8,.24,3.8),(4.6,2.6,.48)),
}
class FireworkGenerator:
    def __init__(self,rng):self.rng=rng;self.names=tuple(PALETTES);self.last_assignment=None
    def assign_colors(self,directions,speeds,style,palette=None):
        options=self.names
        name=palette or options[int(self.rng.integers(len(options)))];p=np.asarray(PALETTES[name],'f4');n=len(speeds)
        rank=np.empty(n,dtype='f4');rank[np.argsort(speeds)]=np.linspace(0,1,n)
        # A shell contains coherent lobes, with different colors in inner/middle/outer bands.
        angle=np.arctan2(directions[:,1],directions[:,0])+self.rng.uniform(0,2*np.pi)
        sector=np.floor((angle%(2*np.pi))/(np.pi/3)).astype(int)
        band=np.digitize(rank,(.18,.72));group=1+(sector+band*2)%4
        group[rank<.07]=0
        if style=='waterfall':
            # Still multicolor: gold rain dominates, four colored lobes remain discernible.
            group[(sector%3==0)&(rank>.25)]=2 if name=='red_gold_blue_violet' else 1
        colors=p[group].copy();neighbor=p[1+group%4]
        boundary=np.abs(np.sin(angle*3))
        blend=np.where((boundary<.18)&(group!=0),.16,0).astype('f4')
        colors=colors*(1-blend[:,None])+neighbor*blend[:,None]
        colors*=self.rng.uniform(.78,1.13,(n,1))
        end=colors*.82
        # A minority changes gently to the neighboring hue as the star cools.
        shifting=(sector%3==1)&(rank>.4);end[shifting]=colors[shifting]*.75+neighbor[shifting]*.25
        self.last_assignment={'palette':name,'groups':group.copy(),'rank':rank.copy(),'counts':np.bincount(group,minlength=5).tolist()}
        return colors.astype('f4'),end.astype('f4'),name
