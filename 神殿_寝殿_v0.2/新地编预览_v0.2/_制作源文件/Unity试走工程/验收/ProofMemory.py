"""Sample the test player's own Windows memory counters. Read-only."""
import ctypes as C, ctypes.wintypes as W, csv, time
from pathlib import Path
class Value(C.Structure):
    _fields_=[('status',W.DWORD),('v',C.c_longlong)]
class Entry(C.Structure):
    _fields_=[('name',W.LPWSTR),('value',Value)]
def hardware(pid,output):
    lib=C.WinDLL('pdh.dll')
    q=W.HANDLE()
    if lib.PdhOpenQueryW(None,0,C.byref(q))!=0:raise OSError("PDH open")
    handles=[]
    for kind in ('Dedicated Usage','Shared Usage'):
        count=W.HANDLE()
        status=lib.PdhAddEnglishCounterW(q,fr'\GPU Process Memory(*)\{kind}',0,C.byref(count))
        if status!=0:raise OSError("PDH add "+str(status))
        handles.append(count)
    def memory(handle):
        qty=W.DWORD();space=W.DWORD()
        lib.PdhGetFormattedCounterArrayW(handle,0x400,C.byref(space),C.byref(qty),None)
        if space.value == 0:return 0
        buf=C.create_string_buffer(space.value)
        if lib.PdhGetFormattedCounterArrayW(handle,0x400,C.byref(space),C.byref(qty),buf)!=0:return 0
        items=C.cast(buf,C.POINTER(Entry))
        return round(sum(items[k].value.v for k in range(qty.value) if items[k].name.startswith(f'pid_{pid}_') and items[k].value.status<=1)/1048576,2)
    nv=C.WinDLL('nvml.dll')
    display=W.HANDLE()
    gpu=nv.nvmlInit_v2()==0 and nv.nvmlDeviceGetHandleByIndex_v2(0,C.byref(display))==0
    class Util(C.Structure):
        _fields_=[('gpu',W.DWORD),('memory',W.DWORD)]
    start=time.perf_counter()
    try:
        with open(Path(output)/'adapter.csv','x',newline='',encoding='utf-8') as f:
            log=csv.writer(f)
            log.writerow(['elapsed_s','unix_s','player_dedicated_mib','player_shared_mib','device_temp_C','device_gpu_busy_percent','device_power_W'])
            while True:
                lib.PdhCollectQueryData(q)
                temp=W.DWORD();watt=W.DWORD();util=Util()
                t=temp.value if gpu and nv.nvmlDeviceGetTemperature(display,0,C.byref(temp))==0 else ''
                u=util.gpu if gpu and nv.nvmlDeviceGetUtilizationRates(display,C.byref(util))==0 else ''
                watts=watt.value/1000 if gpu and nv.nvmlDeviceGetPowerUsage(display,C.byref(watt))==0 else ''
                log.writerow([round(time.perf_counter()-start,3),round(time.time(),3),memory(handles[0]),memory(handles[1]),t,u,watts])
                f.flush()
                yield
    finally:
        lib.PdhCloseQuery(q)
        if gpu:nv.nvmlShutdown()
