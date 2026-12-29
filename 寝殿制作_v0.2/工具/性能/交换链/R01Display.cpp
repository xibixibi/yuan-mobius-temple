#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <dxgi1_6.h>
#include <d3d12.h>
#include <process.h>
#include <atomic>
#include <cstdio>
#include <cwchar>
#include <cstdint>
#include "IUnityInterface.h"
#include "IUnityGraphics.h"
#include "IUnityGraphicsD3D12.h"

// Explicit one-shot Win64 probe. Only OnRender accesses Unity's graphics API.
// Status: 0 idle, 1 armed, 2 sampling, 3 draining, 4 closed, negative failure.
namespace {
using Tick = long long;
struct Sample {
    Tick q0,q1,q2,q3;
    UINT foreground, last;
    HRESULT hrLast, hrFrame, hrMedia;
    DXGI_FRAME_STATISTICS frame;
    DXGI_FRAME_STATISTICS_MEDIA media;
};
constexpr unsigned Capacity=90000;
struct Capture {
    HWND window{};
    DWORD pid{};
    wchar_t output[32768]{}, flag[32768]{};
    Tick frequency{};
    bool longRun{};
    UINT api{}, flags{};
    DXGI_SWAP_CHAIN_DESC desc{};
    IDXGISwapChain* chain{};
    HANDLE thread{};
};
Capture cfg;
SRWLOCK lifecycle=SRWLOCK_INIT;
struct Exclusive {
    Exclusive(){AcquireSRWLockExclusive(&lifecycle);}
    ~Exclusive(){ReleaseSRWLockExclusive(&lifecycle);}
};
IUnityInterfaces* interfaces=nullptr;
IUnityGraphics* graphics=nullptr;
std::atomic<int> state{0};
std::atomic<bool> stop{false}, shutting{false};

Tick qpc() {
    LARGE_INTEGER t{};
    QueryPerformanceCounter(&t);
    return t.QuadPart;
}
bool paused() {
    if(GetFileAttributesW(cfg.flag)!=INVALID_FILE_ATTRIBUTES) return true;
    return GetLastError()!=ERROR_FILE_NOT_FOUND;
}
bool own(HWND window,DWORD pid) {
    DWORD actual=0;
    return window && pid==GetCurrentProcessId() &&
        GetWindowThreadProcessId(window,&actual)!=0 && actual==pid;
}
bool foreground() {
    return GetForegroundWindow()==cfg.window && IsWindowVisible(cfg.window) && !IsIconic(cfg.window);
}

constexpr char header[]=
 "seq,qpc_begin,qpc_last,qpc_stats,qpc_end,qpc_hz,pid,hwnd,foreground,hr_last,last_present_count,"
 "hr_stats,present_count,present_refresh_count,sync_refresh_count,sync_qpc_time,sync_gpu_time,"
 "hr_media_qi,hr_media,media_present_count,media_present_refresh_count,media_sync_refresh_count,"
 "media_sync_qpc_time,media_sync_gpu_time,composition_mode,approved_present_duration,unity_api,"
 "swap_effect,swap_flags,present_flags,width,height\n";

bool writeRows(HANDLE f,const Sample* samples,unsigned first,unsigned count,HRESULT qi) {
    char block[65536];
    DWORD used=first==0 ? sizeof(header)-1 : 0;
    if(used) memcpy(block,header,used);
    auto flush=[&](){
        if(paused()) return false;
        DWORD sent=0;
        if(!WriteFile(f,block,used,&sent,nullptr) || sent!=used) return false;
        used=0;
        return true;
    };
    bool ok=true;
    for(unsigned i=0;i<count && ok;++i) {
        if(sizeof(block)-used<1024 && !flush()){ok=false;break;}
        const auto& s=samples[i];
        const auto& a=s.frame;
        const auto& m=s.media;
        int n=snprintf(block+used,sizeof(block)-used,
          "%u,%lld,%lld,%lld,%lld,%lld,%lu,%llu,%u,%ld,%u,"
          "%ld,%u,%u,%u,%lld,%lld,%ld,%ld,%u,%u,%u,%lld,%lld,%u,%u,%u,%u,%u,%u,%u,%u\n",
          first+i+1,s.q0,s.q1,s.q2,s.q3,cfg.frequency,cfg.pid,reinterpret_cast<uintptr_t>(cfg.window),
          s.foreground,s.hrLast,s.last,s.hrFrame,a.PresentCount,a.PresentRefreshCount,
          a.SyncRefreshCount,a.SyncQPCTime.QuadPart,a.SyncGPUTime.QuadPart,qi,s.hrMedia,
          m.PresentCount,m.PresentRefreshCount,m.SyncRefreshCount,m.SyncQPCTime.QuadPart,
          m.SyncGPUTime.QuadPart,static_cast<UINT>(m.CompositionMode),m.ApprovedPresentDuration,
          cfg.api,static_cast<UINT>(cfg.desc.SwapEffect),cfg.desc.Flags,cfg.flags,
          cfg.desc.BufferDesc.Width,cfg.desc.BufferDesc.Height);
        if(n<=0 || static_cast<size_t>(n)>=sizeof(block)-used) ok=false;
        else used+=static_cast<DWORD>(n);
    }
    return ok && flush() && !paused() && FlushFileBuffers(f);
}

HANDLE openNew() {
    if(paused()) return INVALID_HANDLE_VALUE;
    return CreateFileW(cfg.output,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
}
bool save(const Sample* samples,unsigned count,HRESULT qi) {
    HANDLE f=openNew();
    if(f==INVALID_HANDLE_VALUE)return false;
    const bool ok=writeRows(f,samples,0,count,qi);
    return CloseHandle(f) && ok;
}

// Long mode: one producer and one writer. Sequence numbers never wrap with
// the ring. Publishing an index releases fully initialized samples. Slots are
// not reusable until the writer has flushed their entire batch successfully.
struct Spool {
    Sample* samples;
    HRESULT qi;
    std::atomic<unsigned> published{0}, consumed{0};
    std::atomic<int> failure{0};
    std::atomic<bool> done{false};
    static constexpr unsigned Batch=512;
    HANDLE ready{};
    Spool(Sample* data,HRESULT mediaQI):samples(data),qi(mediaQI){}
};
unsigned __stdcall writer(void* argument) {
    auto& q=*static_cast<Spool*>(argument);
    HANDLE file=openNew();
    if(file==INVALID_HANDLE_VALUE){q.failure.store(paused()?-8:-12);return 0;}
    unsigned first=0;
    for(;;) {
        if(paused()){q.failure.store(-8);break;}
        const bool done=q.done.load();
        const unsigned end=q.published.load();
        const unsigned pending=end-first;
        if(done && !pending) break;
        if(!done && pending<Spool::Batch) {
            if(WaitForSingleObject(q.ready,100)==WAIT_FAILED){q.failure.store(-12);break;}
            continue;
        }
        const unsigned pos=first%Capacity;
        const unsigned available=pending<Spool::Batch?pending:Spool::Batch;
        const unsigned length=available<Capacity-pos?available:Capacity-pos;
        if(!writeRows(file,q.samples+pos,first,length,q.qi)) {
            q.failure.store(paused()?-8:-12);
            break; // Leave the partial file in place. Never reopen, overwrite or skip.
        }
        first+=length;
        q.consumed.store(first);
    }
    if(!CloseHandle(file))q.failure.store(-12);
    return 0;
}

// One-shot high resolution timer. No timeBeginPeriod or vblank synchronization.
// Each new delay starts after sampling, without a backlog of catch-up polls.
unsigned __stdcall worker(void*) {
    auto chain=cfg.chain;
    IDXGISwapChainMedia* media=nullptr;
    const HRESULT qi=chain->QueryInterface(IID_PPV_ARGS(&media));
    auto samples=static_cast<Sample*>(VirtualAlloc(nullptr,Capacity*sizeof(Sample),
                            MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    HANDLE timer=CreateWaitableTimerExW(nullptr,nullptr,CREATE_WAITABLE_TIMER_HIGH_RESOLUTION,
                                        TIMER_MODIFY_STATE|SYNCHRONIZE);
    int result=(!samples || !timer)?-6:4;
    const Tick start=qpc(),deadline=start+(cfg.longRun?2160:75)*cfg.frequency;
    Spool spool(samples,qi);
    HANDLE outputThread=nullptr;
    if(result==4 && cfg.longRun) {
        spool.ready=CreateEventW(nullptr,FALSE,FALSE,nullptr);
        if(spool.ready)outputThread=reinterpret_cast<HANDLE>(_beginthreadex(nullptr,0,writer,&spool,0,nullptr));
        if(!outputThread)result=-6;
    }
    Tick nextCheck=start;
    unsigned count=0;
    LARGE_INTEGER due{};
    due.QuadPart=-10000;
    if(result==4 && !stop.load()) state.store(2);
    while(result==4 && !stop.load()) {
        const Tick now=qpc();
        if(now>=deadline || (!cfg.longRun && count>=Capacity)){result=-7;break;}
        if(cfg.longRun) {
            const int error=spool.failure.load();
            if(error){result=error;break;}
            // Fail rather than wait for a slow disk or overwrite an unread slot.
            if(count-spool.consumed.load()>=Capacity){result=-13;break;}
        }
        if(now>=nextCheck) {
            if(paused()){result=-8;break;}
            if(!own(cfg.window,cfg.pid)){result=-9;break;}
            nextCheck=now+cfg.frequency/50;
        }
        Sample& s=samples[count%Capacity];
        if(count>=Capacity)s=Sample{};
        ++count;
        const bool front=foreground();
        s.q0=qpc();
        s.hrLast=chain->GetLastPresentCount(&s.last);
        s.q1=qpc();
        s.hrFrame=chain->GetFrameStatistics(&s.frame);
        s.q2=qpc();
        s.hrMedia=media ? media->GetFrameStatisticsMedia(&s.media) : E_NOINTERFACE;
        s.q3=qpc();
        s.foreground=(front && foreground())?1u:0u;
        if(cfg.longRun) {
            spool.published.store(count);
            if(count%Spool::Batch==0 && !SetEvent(spool.ready)){result=-12;break;}
            if(!s.foreground){result=-14;break;}
        }
        if(stop.load()) break;
        if(!SetWaitableTimerEx(timer,&due,0,nullptr,nullptr,nullptr,0) ||
            WaitForSingleObject(timer,50)==WAIT_FAILED) {result=-10;break;}
    }
    state.store(3);
    if(timer) CloseHandle(timer);
    if(media) media->Release();
    chain->Release();
    if(!count && result==4) result=-11;
    if(shutting.load() || paused()) result=-8;
    // Preserve incomplete rows after timing/ownership failures, but never certify them.
    if(outputThread) {
        spool.done.store(true);
        SetEvent(spool.ready);
        // Join here on the worker, never on the managed stop call.
        WaitForSingleObject(outputThread,INFINITE);
        CloseHandle(outputThread);
        if(int error=spool.failure.load())result=error;
        else if(spool.consumed.load()!=count)result=-12;
        if(paused())result=-8;
    } else if(!cfg.longRun && count && result!=-8 && !save(samples,count,qi)) result=-12;
    if(spool.ready)CloseHandle(spool.ready);
    if(samples) VirtualFree(samples,0,MEM_RELEASE);
    state.store(result);
    return 0;
}

void UNITY_INTERFACE_API OnRender(int id) {
    if(id!=1 || state.load()!=1) return;
    Exclusive guard;
    int pending=1;
    if(shutting.load() || cfg.thread || !state.compare_exchange_strong(pending,5)) return;
    if(stop.load() || paused()){state.store(-8);return;}
    if(!interfaces || !graphics || graphics->GetRenderer()!=kUnityGfxRendererD3D12){
        state.store(-2);return;
    }
    IDXGISwapChain* chain=nullptr;
    if(auto* v8=interfaces->Get<IUnityGraphicsD3D12v8>()) {
        chain=v8->GetSwapChain();
        cfg.api=8;cfg.flags=v8->GetPresentFlags();
    } else if(auto* v7=interfaces->Get<IUnityGraphicsD3D12v7>()) {
        chain=v7->GetSwapChain();
        cfg.api=7;cfg.flags=v7->GetPresentFlags();
    }
    if(!chain){state.store(-3);return;}
    chain->AddRef();
    if(FAILED(chain->GetDesc(&cfg.desc)) || cfg.desc.OutputWindow!=cfg.window ||
        !own(cfg.window,cfg.pid) || !foreground()) {
        chain->Release();state.store(-4);return;
    }
    cfg.chain=chain;
    cfg.thread=reinterpret_cast<HANDLE>(_beginthreadex(nullptr,0,worker,nullptr,0,nullptr));
    if(!cfg.thread){chain->Release();state.store(-5);}
    // Internal state 5 claims this one-shot callback until the worker publishes 2.
}

void UNITY_INTERFACE_API Device(UnityGfxDeviceEventType evt) {
    if(evt==kUnityGfxDeviceEventShutdown || evt==kUnityGfxDeviceEventBeforeReset) {
        shutting.store(true);
        stop.store(true);
    }
}
}

#define R01 extern "C" __declspec(dllexport)
R01 Tick __cdecl R01DisplayQpc(){return qpc();}
R01 Tick __cdecl R01DisplayFrequency(){
    LARGE_INTEGER t{}; QueryPerformanceFrequency(&t); return t.QuadPart;
}
R01 UnityRenderingEvent __cdecl R01DisplayEvent(){return OnRender;}
static int arm(HWND window,DWORD pid,const wchar_t* csv,const wchar_t* flag,bool longRun) {
    Exclusive guard;
    if(state.load()!=0 || shutting.load() || !interfaces || !graphics) return -1;
    if(!own(window,pid) || !csv || !flag || wcslen(csv)>=_countof(cfg.output) ||
       wcslen(flag)>=_countof(cfg.flag) || !*csv || !*flag || !_wcsicmp(csv,flag)) return -1;
    wcscpy_s(cfg.output,csv);
    wcscpy_s(cfg.flag,flag);
    if(paused() || GetFileAttributesW(csv)!=INVALID_FILE_ATTRIBUTES) return -1;
    cfg.window=window;cfg.pid=pid;cfg.frequency=R01DisplayFrequency();
    cfg.longRun=longRun;
    if(cfg.frequency<=0) return -1;
    state.store(1);
    return 1;
}
R01 int __cdecl R01DisplayArm(HWND window,DWORD pid,const wchar_t* csv,const wchar_t* flag) {
    return arm(window,pid,csv,flag,false);
}
R01 int __cdecl R01DisplayArmLong(HWND window,DWORD pid,const wchar_t* csv,const wchar_t* flag) {
    return arm(window,pid,csv,flag,true);
}
R01 int __cdecl R01DisplayStatus(){
    const int status=state.load();
    if(status==5) return stop.load()?3:1;
    if(status==2 && stop.load()) return 3;
    if(status==4 || status<0) {
        if(!TryAcquireSRWLockExclusive(&lifecycle)) return 3;
        bool closed=true;
        if(cfg.thread) {
            closed=WaitForSingleObject(cfg.thread,0)==WAIT_OBJECT_0;
            if(closed){CloseHandle(cfg.thread);cfg.thread=nullptr;}
        }
        ReleaseSRWLockExclusive(&lifecycle);
        if(!closed) return 3;
    }
    return status;
}
R01 void __cdecl R01DisplayStop(){
    if(state.load()==0) return;
    stop.store(true);
    int pending=1;
    state.compare_exchange_strong(pending,-8);
}
extern "C" void UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API UnityPluginLoad(IUnityInterfaces* api) {
    interfaces=api;
    graphics=api?api->Get<IUnityGraphics>():nullptr;
    if(graphics) graphics->RegisterDeviceEventCallback(Device);
}
extern "C" void UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API UnityPluginUnload() {
    shutting.store(true);
    stop.store(true);
    if(graphics) graphics->UnregisterDeviceEventCallback(Device);
    HANDLE thread=nullptr;
    {
        Exclusive guard;
        thread=cfg.thread;
        cfg.thread=nullptr;
        interfaces=nullptr;
        graphics=nullptr;
    }
    // Normal Stop never waits. Unload must not return into an unmapped thread.
    if(thread){ WaitForSingleObject(thread,INFINITE);CloseHandle(thread); }
}