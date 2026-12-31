from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import importlib,json,subprocess,sys
base=Path(__file__).resolve().parents[1];out=base/'纹样';out.mkdir(exist_ok=True)
def make(mod):
 pats=importlib.import_module(mod+'pattern').patterns()
 info={}
 for code,(name,ref,learn,tech,body) in pats.items():
  ref=str(ref);assert (base/'馆藏'/(ref+'.jpg')).exists()
  info[code]=dict(name=name,ref=ref,learn=learn,tech=tech)
  (out/(code+'.svg')).write_text('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1800" height="900" viewBox="0 0 600 300">'+body+'</svg>',encoding='utf8')
 node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
 subprocess.run([str(node/'bin/node.exe'),'-e',"""const sharp = require(process.argv[1]+'/node_modules/sharp');(async()=>{for(const key of process.argv.slice(2)) {await sharp(key+'.svg').png().toFile(key+'.png')}})()""",str(node),*pats],cwd=out,check=True)
 (out/(mod+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
def read():
 a={}
 for f in out.glob('*.json'):a.update(json.loads(f.read_text('utf8')))
 return a
def proof():
 files=sorted(out.glob('???.png'))
 sheet=Image.new('RGB',(1320,226*((len(files)+2)//3)),'#f5eedf')
 for i,f in enumerate(files):sheet.paste(Image.open(f).resize((436,218),Image.Resampling.LANCZOS),(440*(i%3),226*(i//3)))
 sheet.save(base.parent/'.本地保留'/'orn-proof.jpg',quality=93)
if __name__=='__main__':
 for m in sys.argv[1:]:make(m)
 proof()
