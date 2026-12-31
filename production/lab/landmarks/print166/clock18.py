"""Modal GPU only. Low-level verification for the private 18-second print of 166.

The transport checker compares FFplay filter callbacks with an independent
sequential decode. Keep all callback arrivals, including any decoder padding.
SDL dummy output cannot establish physical playback, viewing or listening.
"""
from pathlib import Path as P
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import time
import zlib

task_id = os.environ.get("MODAL_TASK_ID", "")
gpu = os.environ.get("NY27_CLOUD_GPU", "")
job_id = os.environ.get("NY27_JOB_ID", "")
request_path = P(os.environ.get("NY27_REQUEST_FILE", ""))
if not (sys.platform == "linux" and task_id.strip() and os.environ.get("NY27_PROVIDER") == "Modal"
        and re.fullmatch("GPU-[0-9a-fA-F-]{36}", gpu)
        and re.fullmatch("ny27-[0-9a-f]{32}", job_id) and P("/dev/nvidiactl").exists()
        and request_path.is_absolute() and request_path.is_file() and not request_path.is_symlink()):
    raise SystemExit("Verified Modal GPU required. Pause and notify owner.")
if sp.check_output(["nvidia-smi","--query-gpu=uuid","--format=csv,noheader"],
                   text=True).splitlines() != [gpu]:
    raise SystemExit("Cloud GPU identity mismatch. Pause and notify owner.")
request_bytes = request_path.read_bytes()
request = json.loads(request_bytes)["request"]
if not re.fullmatch("[a-z][a-z0-9_]{1,42}",request):
    raise SystemExit("Unrecognised Modal request")
if not __debug__:
    raise SystemExit("Checks require Python assertions enabled")
import numpy as np

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checksum(data):
    # FFmpeg uses zero as the initial value for its image and audio checksums.
    return "%08X" % (zlib.adler32(data,0) & 0xffffffff)

def summary(values):
    if not len(values):
        return None
    return dict(zip(("min","median","p95","max"),
                    np.round(np.percentile(values,[0,50,95,100]),6).tolist()))

provenance = dict(remote="Modal",gpu=gpu,request=request,request_id=job_id,
                  request_sha=sha(request_bytes), modal_task_id=task_id)

def check_inputs(file,manifest,side_sha):
    assert sha(file.read_bytes()) == manifest["sha256"]
    assert sha(P(str(file)+".json").read_bytes()) == side_sha

class ProbeError(ValueError):
    """Invalid media input. A GPU identity failure always remains fatal."""

def probe(file,*args):
    proc = sp.run(["ffprobe","-v","error",*args,"-of","json",file.name],
                  cwd=file.parent,capture_output=True,check=True,timeout=45)
    if proc.stderr:
        raise ProbeError("FFprobe reported errors. Inspect this print privately.")
    return json.loads(proc.stdout)

def decode(file,*args):
    return sp.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-noautorotate",
                            "-i",file.name,*args,"-"],cwd=file.parent,timeout=60)

def neutral_metadata(meta):
    """The numeric MP4 is the only possible first-account handoff. Do not send these records."""
    # Permit the technical tags of the private mux. Fail closed on unexpected text
    # without echoing its contents, including titles, comments, artist or chapter names.
    patterns = {
        "major_brand":r"(?:isom|mp41|mp42|iso[2-9])",
        "minor_version":r"\d+",
        "compatible_brands":r"(?:isom|iso[2-9]|mp41|mp42|avc1)+",
        "encoder":r"Lav[cf][0-9.]+(?: libx264| aac)?",
        "language":r"und",
        "handler_name":r"(?:VideoHandler|SoundHandler)",
        "vendor_id":r"(?:\[0\]){4}",
        "creation_time":r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z",
    }
    if meta.get("chapters") or meta.get("programs") or len(meta["streams"]) != 2:
        raise ValueError("Additional tracks or navigation data require private title inspection.")
    kept = {}
    for scope,item in [("format",meta["format"]),*((s["codec_type"],s) for s in meta["streams"])]:
        if item.get("disposition",{}).get("attached_pic") or item.get("closed_captions"):
            raise ValueError("Additional picture or caption channel detected.")
        tags = item.get("tags",{})
        for k,value in tags.items():
            if k.lower() not in patterns or not re.fullmatch(patterns[k.lower()],str(value)):
                raise ValueError("Unexpected descriptive metadata. Withhold this print from first accounts.")
        kept[scope] = tags
    return dict(checked="FFprobe format and stream tags, chapters, programs, captions flag and track inventory",
                tags=kept,nominal_title_present=False,unexpected_text=False,
                limits="No inspection of visible or spoken content, opaque user data or a receiving application. "
                       "Do not share paths, sidecars, request IDs or reports with unbriefed viewers.")

def parsed(line,key):
    match = re.search(r"(?<!\w)"+re.escape(key)+r":\s*([^\s]+)",line)
    if not match:
        raise ValueError("Missing FFplay field "+key+" in "+repr(line[:640]))
    return match.group(1)

def collect(file):
    """Read FFplay logs on the worker. Wall times refer to receipt of a log line."""
    import threading
    args = ["ffplay","-hide_banner","-autoexit","-loglevel","info","-nostats",
            "-sync","audio","-noframedrop","-filter_threads","1",
            "-vf","showinfo","-af","ashowinfo","-volume","0",
            "-window_title",file.stem,file.name]
    env = dict(os.environ,SDL_AUDIODRIVER="dummy",SDL_VIDEODRIVER="dummy",
               SDL_RENDER_DRIVER="software",SDL_NOMOUSE="1",AV_LOG_FORCE_NOCOLOR="1")
    log = hashlib.sha256()
    observed = []
    setup = []
    clock = set()
    start = time.monotonic_ns()
    with sp.Popen(args,cwd=file.parent,env=env,stdin=sp.DEVNULL,
                  stderr=sp.PIPE,stdout=sp.DEVNULL) as proc:
        watchdog = threading.Timer(30,proc.kill)
        watchdog.start()
        try:
            for raw in proc.stderr:
                arrival = time.monotonic_ns()-start
                log.update(raw)
                if b" pts:" in raw or b"checksum:" in raw:
                    observed.append((raw.decode("utf-8","replace"),arrival))
                elif b"config in time_base:" in raw and b"Parsed_showinfo" in raw:
                    entry = raw.decode("utf-8","replace")
                    setup.append(entry)
                    clock.update(re.findall(r"config in time_base:\s*(\d+/\d+)",entry))
                elif len(setup)<48:
                    setup.append(raw.decode("utf-8","replace")[:600])
            rc = proc.wait(timeout=5)
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()
    elapsed = (time.monotonic_ns()-start)/1e9
    pictures,sounds = [],[]
    video_pts,audio_pts = [],[]
    # Filter configuration and ancillary log lines are separate from callbacks.
    # Keep every observed line and arrival for the audit, even malformed entries.
    ledger=P("records")/(file.stem+"-log-"+log.hexdigest()[:12]+".json")
    with ledger.open("x",encoding="utf8") as target:
        json.dump(dict(stderr_sha256=log.hexdigest(),elapsed=elapsed,rc=rc,
                       args=args,observed=observed,provenance=provenance,setup=setup),target)
    if rc != 0:
        raise RuntimeError(f"FFplay dummy run ended with status {rc}. No playback evidence.")
    if len(clock)>1:
        raise ValueError("FFplay changed video filter time base within one launch")
    # Concurrent ffplay thread prefixes can go missing or share a line
    # with another message. Accept only complete callback records. The
    # transport checker requires exact order, timestamps and payload checksums.
    for rawtext,ns in observed:
        marks=list(re.finditer(r"n:\s*\d+\s+pts:\s*-?\d+\s+pts_time:",rawtext))
        if not marks:
            print("CHECKPOINT unmatched line",repr(rawtext[:220]),flush=True)
        for i,mark in enumerate(marks):
            line=rawtext[mark.start():marks[i+1].start() if i+1<len(marks) else None]
            if 'checksum:' not in line:
                print("CHECKPOINT fragment",repr(line[:220]),flush=True)
                continue
            take=lambda name:parsed(line,name)
            tick=int(take('n'))
            pts=int(take('pts'))
            pts_time=float(take('pts_time'))
            fmt,check=take('fmt'),take('checksum')
            if re.search(r"(?<!\w)nb_samples:",line):
                sounds.append([tick,pts,int(take('nb_samples')),int(take('rate')),fmt,check,ns/1e9])
                audio_pts.append([tick,pts,pts_time,int(take('channels')),ns])
            elif re.search(r"(?<!\w)s:\d+x\d+",line):
                pictures.append([tick,pts_time,take('s'),fmt,check,ns/1e9])
                video_pts.append([tick,pts,ns])
            else:
                print("CHECKPOINT type unknown",repr(line[:220]),flush=True)
    return args,elapsed,pictures,sounds,video_pts,audio_pts,log.hexdigest(),next(iter(clock),None)
