"""Make a portable audit package. Originals remain in the individual test folders."""
from pathlib import Path
import json,csv,re
from argparse import ArgumentParser
from stage_release import put,tree,A,U,digest
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as fh:return list(csv.DictReader(fh))
def read(f):
    return json.loads(f.read_text('utf-8-sig'))
def main(q):
    release=q.dest; qa=release/'验收'; data=qa/'实测数据'
    run=q.run; stats=run/'验收'
    assert qa.is_dir(),qa
    for f in stats.iterdir():
        if f.is_file():put(f,qa/f.name)
    for f in (stats/'实测数据').rglob('*'):
        if not f.is_file():continue
        if f.suffix in ('.txt','.csv','.json','.log') and f.name!='player.log':
            put(f,data/f.relative_to(stats/'实测数据'))
        if f.name=='player.log':
            # Original log paths contain the local account, so use a relative label for the Player.
            dst=data/f.relative_to(stats/'实测数据')
            dst.parent.mkdir(exist_ok=True,parents=True)
            origin=f.read_text('utf-8-sig',errors='replace')
            for old,new in ((str(q.stage),'[Unity]'),(str(Path.home()),'[User]'),(str(run.parent),'[QA]')):
                origin=origin.replace(old,new).replace(old.replace('\\','/'),new)
            dst.write_text(origin,encoding='utf-8')
    for f in (run/'影像').glob('*.mp4'):
        put(f,release/f.name)
    for k in ('film','guide'):
        v=read(qa/'影片复核.json')[k]
        assert digest(release/v['file'])==v['sha256']
    for sub in ('画质对照',):tree(run/sub,qa/sub)
    for sub in ('panel','doors','landing','sign-front','signs'):
        base=stats/'实测数据'/sub
        for shot in base.glob('*.jpg'):put(shot,qa/'专项复查'/sub/shot.name)
    for f in (q.walk/'site.csv',q.walk/'walk.txt'):
        put(f,qa/'通行'/f.name)
    for f in (q.assembly/'抬头检查.csv',q.assembly/'未命中明细.csv'):put(f,qa/'建筑'/f.name)
    put(q.layers,qa/'双面污染动态.csv')
    put(q.anchors,qa/'观察点.csv')
    chairs=next(A.glob('05_*/proof'))
    for f in chairs.glob('*.png'):put(f,qa/'座席'/f.name)
    for f in (chairs/'checks.json',chairs.parent/'说明.md'):put(f,qa/'座席'/f.name)
    for f in [*A.glob('07_*/*.json'),*A.glob('07_*/壁画清单.md'),*A.glob('08_*/Sources.json')]:
        put(f,qa/'作品来源'/f.name)
    for f in sorted(A.glob('15_*/*.md')):
        put(f,qa/'美术评审原稿'/f.name)
    final=next(A.glob('15_*/World12_终审.md'))
    review=final.read_text('utf-8-sig')
    links=re.findall(r'\]\(((?:细部|专项|灰模)/[^)]+)\)',review)
    assert len(links)>=45 and all((release/link).is_file() for link in links)
    put(final,release/'美术终审.md')
    put(final.with_suffix('.json'),qa/'美术评审原稿'/final.with_suffix('.json').name)
    if q.perf:tree(q.perf,qa/'性能复算')
    for f in (qa/'通行/site.csv',qa/'建筑/抬头检查.csv',qa/'双面污染动态.csv',qa/'回归结果.txt'):
        assert f.stat().st_size>100,f
    assert len(rows(qa/'通行/site.csv'))==154 and all(r['result']=='PASS' for r in rows(qa/'通行/site.csv'))
    assert len(rows(qa/'双面污染动态.csv'))==300
    assert len(list((qa/'座席').glob('*.png')))==6
    print('Portable evidence',sum(1 for f in qa.rglob('*') if f.is_file()))
if __name__=='__main__':
    p=ArgumentParser()
    for key in ('run','dest','stage','walk','assembly','layers','anchors'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--perf',type=Path)
    main(p.parse_args())
