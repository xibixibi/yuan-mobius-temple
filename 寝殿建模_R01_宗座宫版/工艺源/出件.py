from pathlib import Path
for f in ['工坊','坐箱','交付']:exec((Path(__file__).resolve().parent/(f+'.py')).read_text(encoding='utf-8-sig'))
