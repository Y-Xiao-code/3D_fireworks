"""Nonblocking timestamp pairs; safe inside the app's GL_TIME_ELAPSED query."""
import ctypes
import sys

class GpuTimer:
    def __init__(self):
        self.samples=[];self.pending=[];self.current=None;self.supported=False
        if sys.platform!='win32':return
        gl=ctypes.WinDLL('opengl32');get=gl.wglGetProcAddress;get.argtypes=[ctypes.c_char_p];get.restype=ctypes.c_void_p
        def proc(name,result,*args):return ctypes.WINFUNCTYPE(result,*args)(get(name.encode()))
        self.gen=proc('glGenQueries',None,ctypes.c_int,ctypes.POINTER(ctypes.c_uint))
        self.counter=proc('glQueryCounter',None,ctypes.c_uint,ctypes.c_uint)
        self.available=proc('glGetQueryObjectiv',None,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_int))
        self.result=proc('glGetQueryObjectui64v',None,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_uint64))
        self.delete=proc('glDeleteQueries',None,ctypes.c_int,ctypes.POINTER(ctypes.c_uint));self.supported=True
        ids=(ctypes.c_uint*16)();self.gen(16,ids);self.ids=list(ids);self.free=[(self.ids[i],self.ids[i+1]) for i in range(0,16,2)]
    def begin(self):
        if not self.supported:return
        while self.pending:
            pair=self.pending[0];ready=ctypes.c_int();self.available(pair[1],0x8867,ctypes.byref(ready))
            if not ready.value:break
            self.pending.pop(0);a=ctypes.c_uint64();b=ctypes.c_uint64();self.result(pair[0],0x8866,ctypes.byref(a));self.result(pair[1],0x8866,ctypes.byref(b));self.samples.append((b.value-a.value)/1e6);self.free.append(pair)
        if self.free:self.current=self.free.pop();self.counter(self.current[0],0x8E28)
    def end(self):
        if self.current:self.counter(self.current[1],0x8E28);self.pending.append(self.current);self.current=None
    def release(self):
        if self.supported:self.delete(len(self.ids),(ctypes.c_uint*len(self.ids))(*self.ids))
