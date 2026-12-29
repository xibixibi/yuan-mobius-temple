"""Validate archive contents, folder digests and optional unpack to a fresh directory."""
from pathlib import Path,PurePosixPath
from argparse import ArgumentParser
from hashlib import sha256
from zipfile import ZipFile
import sys
from stage_release import digest
def manifest(f):
    items={}
    for line in f.read_text('utf-8-sig').splitlines():
        check,name=line.split('  ',1)
        if len(check)!=64 or name in items:raise ValueError(name)
        p=PurePosixPath(name)
        if '..' in p.parts or p.is_absolute() or '\\' in name or ':' in name:raise ValueError(name)
        items[name]=check
    if not items:raise ValueError(f)
    return items
def folder(base,ledger,exclude=None):
    actual={p.relative_to(base).as_posix()for p in base.rglob('*') if p.is_file() and p!=exclude}
    if actual!=set(ledger):raise ValueError('Unexpected files '+str(sorted(actual.symmetric_difference(ledger))[:6]))
    for name,expect in ledger.items():
        p=base/name
        if p.is_symlink() or digest(p)!=expect:raise ValueError(p)
    print('Directory OK',base.name,len(actual),flush=True)
def archive(root,foldername,title,pattern,out):
    ledger=manifest(root/'验收'/title)
    zfile,=root.glob(pattern)
    if manifest(zfile.with_suffix('.zip.sha256'))!={zfile.name:digest(zfile)}:raise ValueError(zfile)
    with ZipFile(zfile) as z:
        names=[foldername+'/'+n for n in ledger]
        if len(z.infolist())!=len(names) or set(z.namelist())!=set(names):raise ValueError('ZIP names')
        if out:
            out.mkdir(parents=True,exist_ok=False)
            z.extractall(out)
            folder(out/foldername,ledger)
        else:
            for name,expect in ledger.items():
                h=sha256()
                with z.open(foldername+'/'+name) as src:
                    for block in iter(lambda:src.read(1<<20),b''):h.update(block)
                if h.hexdigest()!=expect:raise ValueError(name)
        print('ZIP OK',zfile.name,zfile.stat().st_size,flush=True)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('dest',type=Path)
    p.add_argument('step',choices=('player','source','all'))
    p.add_argument('--extract',type=Path)
    q=p.parse_args()
    if q.step=='player':archive(q.dest,'Windows试玩','Windows文件.sha256','*_Win64.zip',q.extract)
    if q.step=='source':archive(q.dest,'工程','源工程文件.sha256','*_工程与构件库.zip',q.extract)
    if q.step=='all':
        f=q.dest/'交付文件.sha256'
        folder(q.dest,manifest(f),f)
