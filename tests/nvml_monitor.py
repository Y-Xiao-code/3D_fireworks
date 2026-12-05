"""Read-only NVML sampler: avoid repeatedly spawning nvidia-smi under low RAM."""
import ctypes
class GpuMonitor:
    def __init__(self):
        self.lib=ctypes.WinDLL('nvml.dll');self.lib.nvmlInit_v2.restype=ctypes.c_int
        if self.lib.nvmlInit_v2()!=0:raise RuntimeError('NVML unavailable')
        self.handle=ctypes.c_void_p();self.lib.nvmlDeviceGetHandleByIndex_v2.argtypes=[ctypes.c_uint,ctypes.POINTER(ctypes.c_void_p)]
        if self.lib.nvmlDeviceGetHandleByIndex_v2(0,ctypes.byref(self.handle))!=0:raise RuntimeError('NVML device unavailable')
    def sample(self):
        class Memory(ctypes.Structure):_fields_=[('total',ctypes.c_ulonglong),('free',ctypes.c_ulonglong),('used',ctypes.c_ulonglong)]
        class Utilization(ctypes.Structure):_fields_=[('gpu',ctypes.c_uint),('memory',ctypes.c_uint)]
        m=Memory();u=Utilization()
        if self.lib.nvmlDeviceGetMemoryInfo(self.handle,ctypes.byref(m))!=0:raise RuntimeError('NVML memory unavailable')
        self.lib.nvmlDeviceGetUtilizationRates(self.handle,ctypes.byref(u));return [m.used/1048576.,float(u.gpu)]
