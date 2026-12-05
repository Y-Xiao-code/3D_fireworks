"""Re-encode the same lossless original frames; never re-time or interpolate."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
from fireworks.video import VideoExporter
import imageio_ffmpeg
destination=Path(sys.argv[1]);name=destination.stem
exporter=VideoExporter.__new__(VideoExporter);exporter.spooling=True;exporter.spool=sorted((root/'work/exports').glob(name+'_frames_*'))[-1];exporter.frame_count=len(list(exporter.spool.glob('*.png')));exporter.fps=60;exporter.codec='h264';exporter.ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();exporter.wav=root/'work/exports'/(name+'.wav');exporter.path=destination
class ExistingAudio:
    def export(self,*args):pass
exporter.finish(ExistingAudio(),exporter.frame_count/60);print('Encoded',exporter.frame_count,'original frames',flush=True)
