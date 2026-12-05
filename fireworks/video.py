"""Bound encoder buffering for 4K HEVC; original audio/mux implementation is untouched."""
import subprocess
import os
import uuid
from pathlib import Path
from .audio import VideoExporter as OriginalExporter,ROOT

class VideoExporter(OriginalExporter):
    def __init__(self,path,w,h,fps,codec):
        self.spooling=(codec=='h265' and w*h>=3840*2160) or os.environ.get('FIREWORKS_SPOOL_FRAMES')=='1'
        if not self.spooling:
            super().__init__(path,w,h,fps,codec);return
        import imageio_ffmpeg
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);scratch=ROOT/'work/exports';scratch.mkdir(parents=True,exist_ok=True)
        self.temp=scratch/(self.path.stem+'.video.mp4');self.wav=scratch/(self.path.stem+'.wav');self.ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        # A lossless PNG spool separates the GL/driver allocation peak from x265's
        # reference-frame allocation peak. PNGs retain every original rendered frame.
        self.spool=scratch/(self.path.stem+'_frames_'+uuid.uuid4().hex[:8]);self.spool.mkdir();self.frame_count=0;self.width=w;self.height=h;self.fps=fps;self.codec=codec;self.proc=None
    def frame(self,data):
        if self.spooling:
            from PIL import Image
            image=Image.frombuffer('RGB',(self.width,self.height),data,'raw','RGB',0,1);image.save(self.spool/f'{self.frame_count:06d}.png',compress_level=1);self.frame_count+=1;return
        view=memoryview(data)
        for i in range(0,len(view),1048576):self.proc.stdin.write(view[i:i+1048576])
    def finish(self,audio,seconds,offset=0.):
        if not self.spooling:super().finish(audio,seconds,offset);return
        audio.export(self.wav,seconds,offset)
        codec_args=['-c:v','libx265','-x265-params','pools=2:frame-threads=1:rc-lookahead=4:bframes=2:lookahead-slices=0:log-level=error'] if self.codec=='h265' else ['-c:v','libx264','-x264-params','rc-lookahead=4:bframes=2']
        command=[self.ffmpeg,'-y','-loglevel','error','-threads','1','-framerate',str(self.fps),'-i',str(self.spool/'%06d.png'),'-i',str(self.wav),'-map','0:v:0','-map','1:a:0','-vf','vflip','-frames:v',str(self.frame_count)]+codec_args+['-threads','2','-preset','medium','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart','-t',str(seconds),str(self.path)]
        subprocess.run(command,check=True)
