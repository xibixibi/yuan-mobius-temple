"""Decode both local MP4s, compare timing, chapters and optional source frames.

Python 3.10+, NumPy, FFmpeg and FFprobe. All frame analysis is in memory.
This tool never rewrites a JPG or a movie. Output goes to 验收/影片复核.json.
"""
from pathlib import Path
import argparse, csv, hashlib, json, re, subprocess
import numpy as np

def check(ok,msg):
    if not ok:raise ValueError(msg)

def run():
    p=argparse.ArgumentParser()
    p.add_argument("release",type=Path)
    p.add_argument("--ffmpeg",type=Path,default=Path("ffmpeg"))
    p.add_argument("--ffprobe",type=Path)
    p.add_argument("--album",type=Path,help="Full-resolution environment gallery location")
    p.add_argument("--source",action="store_true",help="Also compare all 8130 master JPGs with their decoded frames.")
    a=p.parse_args()
    exe=a.ffmpeg
    probe=a.ffprobe or exe.with_name("ffprobe"+exe.suffix)
    root=a.release.resolve()
    qa=root/"验收";raw=qa/"实测数据"
    album=a.album or root/"高清实机"
    labels=[(1,0,0,0)]*4+[(n,0,0,0) for n in (2,3,4,5,6)]+[(n,1,0,0) for n in
            (6,6,6,6,7,9,10,11,8,12,15)]+[(15,1,1,1),(13,1,1,2),(14,1,1,3),(14,1,1,3),
            (1,1,1,4),(1,1,1,4),(6,1,1,4),(1,0,0,0),(14,1,0,0)]
    help_cues=[[v]for v in (0,6.5,8.5,10.5,13,15.69,21,24.5,26.2,29.25)]
    check(len(labels)==29 and len(help_cues)==10,"chapter counts")
    check(len(set(v[0]for v in labels))==15,"chapters omit rooms")
    check(0==help_cues[0][0]<help_cues[-1][0]<34 and all(u[0]<v[0]for u,v in zip(help_cues,help_cues[1:])),"guide cue timing")
    with (raw/"film/reel.csv").open(encoding="utf-8-sig",newline="")as f:scene=list(csv.DictReader(f))
    check(len(scene)==29,"29 shots")
    for k,(r,(n,t,b,d)) in enumerate(zip(scene,labels)):
        key=f'R{n:02}_'+("Night" if t else "Dawn")+"_"+("B" if b else "A")+f"_D{d}_Q3"
        check([int(r[i])for i in ("shot","first_frame","count","fps")]==[k+1,k*210,210,60],"shot timing")
        check(r["state"]==key and (album/(key+".jpg")).is_file(),"chapter link "+key)
    with (raw/"guide/guide.csv").open(encoding="utf-8-sig",newline="")as f:guide=list(csv.DictReader(f))
    check([int(r["frame"])for r in guide]==list(range(0,2040,60)),"guide sequence")
    check(set(v["room"]for v in guide)=={"5","6","14"} and any(v["hand"]=="True" for v in guide) and
          set(int(v["dirt"])for v in guide)==set(range(5)),"guide actions")
    result={"film_chapters":len(scene),"walkthrough_chapters":len(help_cues),"has_master_comparison":a.source}
    w,h=240,135
    def images(path,source):
        opts=["-framerate","60","-start_number","0"]if source else []
        # Decode each file, then reduce the two sources into the same RGB space.
        mat="bt601" if source else "bt709"
        level="full" if source else "tv"
        pipes=[str(exe),"-v","error","-nostdin","-xerror","-threads","4",*opts,"-i",str(path),
               "-map","0:v:0","-vf",f"scale={w}:{h}:flags=area+accurate_rnd+full_chroma_int:in_color_matrix={mat}:in_range={level}:out_range=full,format=rgb24",
               "-pix_fmt","rgb24","-fps_mode","passthrough","-f","rawvideo","pipe:1"]
        with subprocess.Popen(pipes,stdout=subprocess.PIPE) as proc:
            try:
                while True:
                    buf=proc.stdout.read(w*h*3)
                    if not buf:break
                    check(len(buf)==w*h*3,"short RGB frame")
                    yield np.frombuffer(buf,dtype=np.uint8).reshape(h,w,3)
                check(proc.wait(timeout=40)==0,"decode error")
            finally:
                if proc.poll() is None:proc.kill()
    for tag,name,count in [("film","神殿巡礼",6090),("guide","操作示范",2040)]:
        mp4=root/"影像"/(name+".mp4")
        cmd=[str(probe),"-v","error","-show_entries",
             "stream=width,height,codec_name,profile,avg_frame_rate,r_frame_rate,duration,nb_frames,pix_fmt,color_space,color_range",
             "-of","json",str(mp4)]
        meta=json.loads(subprocess.check_output(cmd))["streams"]
        check(len(meta)==1,"expected a silent video")
        info=meta[0]
        for k,v in dict(width=1920,height=1080,codec_name="h264",pix_fmt="yuv420p",avg_frame_rate="60/1",r_frame_rate="60/1",
                       color_space="bt709",color_range="tv").items():
            check(info.get(k)==v,f"{tag} {k}={info.get(k)}")
        check(int(info["nb_frames"])==count and abs(float(info["duration"])-count/60)<.001,"frame count")
        digest=hashlib.sha256()
        with mp4.open("rb")as f:
            for part in iter(lambda:f.read(1<<20),b""):digest.update(part)
        expected=images(raw/tag/"%05d.jpg",True) if a.source else None
        if a.source:
            files=sorted((raw/tag).glob("*.jpg"))
            check([f.name for f in files]==[f"{i:05}.jpg" for i in range(count)],tag+" master sequence")
        observed=0
        faint=[];movement=[];difference=[];bias=[];prior=None
        for frame,img in enumerate(images(mp4,False)):
            observed+=1
            if 60<=frame<count-60 and int(img.max())-int(img.min())<16:faint.append(frame)
            small=img[::2,::2,:].astype(np.int16)
            if prior is not None:
                delta=float(np.abs(small-prior).mean())
                movement.append(delta)
            prior=small
            if a.source:
                target=next(expected,None)
                check(target is not None,"missing source frame")
                delta=img.astype(np.int16)-target
                difference.append(float(np.abs(delta).mean()))
                bias.append(float(delta.mean()))
        check(observed==count,"truncated video")
        check(not faint,"flat frames beyond fades "+str(faint[:8]))
        if a.source:check(next(expected,None) is None,"extra source frames")
        rec=dict(file=mp4.name,sha256=digest.hexdigest(),bytes=mp4.stat().st_size,stream=info,decoded=observed,
                 flat_frames_excluding_end_seconds=faint,measured_rgb_grid=[w,h])
        if tag=="film":
            rec["mean_motion_by_shot"]=[round(float(np.mean(movement[j*210:j*210+209])),5) for j in range(29)]
            check(min(rec["mean_motion_by_shot"])>.002,"frozen camera shot")
        if a.source:
            rec.update(mean_rgb_mae=round(float(np.mean(difference)),5),max_rgb_mae=round(max(difference),5),
                       worst_frame=int(np.argmax(difference)),mean_rgb_shift=round(float(np.mean(bias)),5),
                       peak_abs_rgb_shift=round(float(np.max(np.abs(bias))),5))
            check(rec["mean_rgb_mae"]<2 and rec["max_rgb_mae"]<6,"unmatched movie and source")
            check(abs(rec["mean_rgb_shift"])<1.2,"systematic luminance drift")
        note="mean/max RGB MAE "+str((rec["mean_rgb_mae"],rec["max_rgb_mae"])) if a.source else "without masters"
        print("PASS",tag,observed,"frames,",note,flush=True)
        result[tag]=rec
    target=qa/("影片复核.json" if a.source else "影片解码.json")
    target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
if __name__=="__main__":run()
