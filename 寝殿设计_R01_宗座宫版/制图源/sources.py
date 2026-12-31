"""List records in the local public-domain reference library without network access."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'馆藏'
if __name__=='__main__':
 for f in sorted(root.glob('*.json')):
  q=json.loads(f.read_text('utf8'))
  assert q['isPublicDomain'] and f.with_suffix('.jpg').is_file()
  print(f.stem,q['accessionNumber'],q['title'],q['objectDate'],q['objectURL'],sep='  ')
