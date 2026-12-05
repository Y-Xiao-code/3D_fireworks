"""Compatibility type names. Whole child-shell generation has been retired.

Use CracklingController and ParticleEngine.burst(..., 'crackling').
Micro events are scheduled by the GPU at live mother positions.
"""
from enum import Enum

class FireworkType(str, Enum):
    SPHERE = 'sphere'
    CRACKLING = 'crackling'
    CASCADING_BURST = 'crackling'
    MULTI_BURST = 'crackling'
