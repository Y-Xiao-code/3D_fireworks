@echo off
cd /d E:\3D_fireworks
fireworks_gpu.exe --quality high
if errorlevel 1 pause
