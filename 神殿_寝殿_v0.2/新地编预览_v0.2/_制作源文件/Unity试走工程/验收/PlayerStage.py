"""Run only our Unity validation build on a temporary noninteractive Win32 desktop."""
import ctypes as C,ctypes.wintypes as W, os, sys, uuid, subprocess, time
from pathlib import Path
class Start(C.Structure):
    _fields_=[('cb',W.DWORD),('reserved',W.LPWSTR),('desktop',W.LPWSTR),('title',W.LPWSTR)]+[(s,W.DWORD) for s in ('x','y','w','h','nx','ny','fill','flags')]+[('show',W.WORD),('unused',W.WORD),('extra',C.c_void_p),('i',W.HANDLE),('o',W.HANDLE),('e',W.HANDLE)]
class Info(C.Structure):
    _fields_=[('process',W.HANDLE),('thread',W.HANDLE),('id',W.DWORD),('tid',W.DWORD)]
def fn(dll,name,r,*args):
    fun=getattr(dll,name);fun.restype=r;fun.argtypes=list(args);return fun
K=C.WinDLL('kernel32',use_last_error=True);U=C.WinDLL('user32',use_last_error=True)
openStage=fn(U,'CreateDesktopW',W.HANDLE,W.LPCWSTR,C.c_void_p,C.c_void_p,W.DWORD,W.DWORD,C.c_void_p)
closeStage=fn(U,'CloseDesktop',W.BOOL,W.HANDLE)
run=fn(K,'CreateProcessW',W.BOOL,W.LPCWSTR,W.LPWSTR,C.c_void_p,C.c_void_p,W.BOOL,W.DWORD,C.c_void_p,W.LPCWSTR,C.POINTER(Start),C.POINTER(Info))
wait=fn(K,'WaitForSingleObject',W.DWORD,W.HANDLE,W.DWORD)
getCode=fn(K,'GetExitCodeProcess',W.BOOL,W.HANDLE,C.POINTER(W.DWORD))
close=fn(K,'CloseHandle',W.BOOL,W.HANDLE)
end=fn(K,'TerminateProcess',W.BOOL,W.HANDLE,W.DWORD)
target=Path(sys.argv[1]).resolve()
if target.name=='新地编_试走.exe' and '-shots' in sys.argv:
    # Only the approved V0.2 baseline runs in this optional comparison.
    import hashlib
    scene=target.parent/'新地编_试走_Data'/'data.unity3d'
    if not target.is_file() or not scene.is_file() or hashlib.sha256(scene.read_bytes()).hexdigest()!=(
            '70aec5147e7430830a5c4ef84ab4189cd090fa031b24fa0118f574df0731dd56'):
        raise ValueError('Expected the approved V0.2 reference')
elif (target.name!='圆与莫比乌斯环_环境重制.exe' or not target.is_file() or
      not any(arg in sys.argv for arg in ['-envProof','-studioProof','-benchStudio','-studioFilm','-driveStudio','-inspectLaunch','-passageAudit','-shots'])):
    raise ValueError('Expected our validation player')
name='YuanQA'+uuid.uuid4().hex
stage=openStage(name,None,None,0,0x0001|0x0002|0x0004|0x0040|0x0080,None)
if not stage:raise C.WinError(C.get_last_error())
info=Info();si=Start();si.cb=C.sizeof(si);si.desktop=name
command=C.create_unicode_buffer(subprocess.list2cmdline(sys.argv[1:]))
try:
    if not run(str(target),command,None,None,False,0x08000000,None,str(target.parent),C.byref(si),C.byref(info)):raise C.WinError(C.get_last_error())
    print('Test player PID',info.id,flush=True)
    close(info.thread)
    try:
        limit=120 if '-inspectLaunch' in sys.argv or '-shots' in sys.argv else 3600
        if '-benchStudio' in sys.argv or '-driveStudio' in sys.argv:
            begin=time.monotonic()
            samples=None
            try:
                from ProofMemory import hardware
                key='-benchStudio' if '-benchStudio' in sys.argv else '-driveStudio'
                samples=hardware(info.id,sys.argv[sys.argv.index(key)+1])
                result=wait(info.process,600)
                while result==258 and time.monotonic()-begin<limit:
                    next(samples)
                    result=wait(info.process,500)
            except Exception as exc:
                print('No thermal samples',exc,flush=True)
                result=wait(info.process,limit*1000)
            finally:
                if samples is not None:samples.close()
        else:result=wait(info.process,limit*1000)
        if result==258:
            end(info.process,11);wait(info.process,10000)
            raise TimeoutError("Test session did not finish")
        if result!=0:raise C.WinError(C.get_last_error())
        value=W.DWORD()
        if not getCode(info.process,C.byref(value)):raise C.WinError(C.get_last_error())
        print('Player exit',value.value,flush=True)
        sys.exit(value.value)
    finally:close(info.process)
finally:closeStage(stage)
