"""python3 render_readme.py -> ../blackhole.webp (animated) + ../blackhole-still.webp"""
import os, subprocess
os.environ.setdefault("CW","20"); os.environ.setdefault("CH","32")
from multiprocessing import Pool
from blackhole import *
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); RATE=10; NF=int(T*RATE); w,h=960,426
B=None
def init():
    global B; B=BlackHole()
def job(i): return cv2.resize(B.frame(i/RATE)[CORE_Y:CORE_Y+1440],(w,h),interpolation=cv2.INTER_AREA).tobytes()
if __name__=="__main__":
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(RATE),"-i","-","-c:v","libx264","-qp","0","-preset","ultrafast","-pix_fmt","yuv444p","/tmp/bh.mkv"],stdin=subprocess.PIPE)
    with Pool(2,init) as po:
        for i,b in enumerate(po.imap(job,range(NF),chunksize=2)):
            p.stdin.write(b)
            if i==0: Image.fromarray(np.frombuffer(b,np.uint8).reshape(h,w,3)).save(f"{OUT}/blackhole-still.webp",quality=88)
    p.stdin.close(); assert p.wait()==0
    subprocess.check_call(["ffmpeg","-y","-loglevel","error","-i","/tmp/bh.mkv","-c:v","libwebp_anim","-lossless","0","-q:v",os.environ.get("Q","40"),"-compression_level","5","-loop","0","-an",f"{OUT}/blackhole.webp"])
