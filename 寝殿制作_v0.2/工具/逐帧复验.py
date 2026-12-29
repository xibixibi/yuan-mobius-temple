"""Read-only verification of short walking cuts. Technical checks only, not a benchmark."""
import csv,sys,hashlib,json,collections
from pathlib import Path
w=Path(__file__).resolve().parents[1]
def check(x, reason):
    if not x:raise ValueError(reason)
def guard():
    if (w.parent/'环境暂停.flag').exists():raise SystemExit("STOP")
guard()
folder=w/'取证'/sys.argv[1]
check(folder.resolve().parent==(w/'取证').resolve(),'wrong batch')
def read(rel):
    guard()
    with (folder/rel).open('r',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def verify(group):
    rows=read(group+'/transit.csv')
    log=(folder/group/'player.log').read_text('utf8')
    count={'transit':4,'walkVideo':1,'prayer':2}[group]
    check(f'R01_TRANSIT runs={count} frames={len(rows)} errors=0' in log,'incomplete '+group)
    check(len(rows)>0 and all(int(b['frame'])==int(a['frame'])+1 and float(b['seconds'])>float(a['seconds']) for a,b in zip(rows,rows[1:])),'discontinuous')
    first=[];ready=[];changes=collections.Counter();mirrors=[];issues=[]
    peaks=collections.defaultdict(int)
    for i in range(count):
        sample=[r for r in rows if int(r['run'])==i]
        check({int(r['leg']) for r in sample}==set(range(10 if group=='prayer' else 20)),'missing leg')
        seq=[];sweeps=0;prev=None;roomseq=[];states=[]
        for r in sample:
            room=int(r['room'])
            if not roomseq or roomseq[-1]!=room:roomseq.append(room)
            state=(room,r['back'],r['night'],r['dirt'])
            if state!=prev:
                if seq and seq[-1]<6:changes['cancelled']+=1
                prev=state;seq=[];states.append(state)
            inside=room==1 or float(r['s'])<=17.5
            env=int(r['environment'])
            check(len(r['lights'].split('|'))==env and all(float(x.rsplit(':',1)[1])>0 for x in r['lights'].split('|')),'light inventory')
            hand=r['hand']=='True'
            check(hand==(group=='transit' and i%2==1) and (float(r['handPower'])>0)==hand,'portable')
            if inside:check(env<=4 and r['shared']=='True','handoff budget')
            zone=('R01' if room==1 else 'door' if inside else 'outside')+('_hand' if hand else '_bare')
            peaks[zone]=max(peaks[zone],env)
            faces=int(r['faces'])
            if i and r is sample[0] and faces==6:
                prior=next(p for p in reversed(rows) if int(p['run'])==i-1)
                check(prior['ready']==r['ready']=='True' and all(prior[k]==r[k] for k in ('room','back','night','dirt','faces','edge','ggx')), 'stale inherited probe')
                seq=[1,2,3,4,5,6]  # carried completed probe, no new sweep counted
            if faces and (not seq or seq[-1]!=faces):
                seq.append(faces)
                check(seq==list(range(1,faces+1)),'face order')
                if faces==1:first.append(int(r['frame']))
                if room==1:
                    if float(r['gainError'])>.0001 or float(r['cursor'])>.0001:issues.append(int(r['frame']))
                    check(all(x.startswith('R01_') for x in r['lights'].split('|')),'stale R01')
                if room==2:check(float(r['cursor'])>=.36999,'R02 exchange')
                if faces==6:sweeps+=1
            if r['ready']=='True':
                check(faces==6 and r['edge']=='256' and r['ggx']=='True','incomplete mirror')
                ready.append(r['frame'])
            if r['photo']:check((folder/group/r['photo']).is_file(),'missing photo')
        check(roomseq==([1] if group=='prayer' else [1,2,1,2,1]),'room sequence')
        check(sample[0]['back']!=sample[-1]['back'] and sample[-1]['ready']=='True','final state')
        if group=='prayer':
            check(log.count('laps=1 exit=')==2 and float(sample[-1]['s'])<7.08,'lamp flip and return')
        else:
            check(float(sample[-1]['s'])<4.36 and sample[-1]['grounded']=='True' and sample[-1]['night']=='False' and sample[-1]['dirt']=='4','bed arrival')
        mirrors.append(sweeps)
    return dict(group=group,frames=len(rows),runs=count,r01_unsettled_faces=issues,peaks=dict(peaks),sweeps=mirrors,ready=len(ready),photos=sum(bool(r['photo']) for r in rows))
manifest=read('工程/hashes.csv')
check([r['sha256'] for r in manifest if r['file'].endswith('Assembly-CSharp.dll')]==[(folder/'assembly.sha256').read_text().strip()],'assembly mismatch')
for group in sys.argv[2:]:
    result=verify(group);print(json.dumps(result))
    if result['r01_unsettled_faces']:sys.exit(2)
guard()

