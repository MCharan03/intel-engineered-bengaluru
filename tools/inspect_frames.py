from pathlib import Path
p=Path('evidence/renaissance/replay/record-frames')
files=sorted(p.glob('frame*.jpg'))
print('total',len(files),'first',files[0].stat().st_mtime if files else None,'last',files[-1].stat().st_mtime if files else None)
t=Path('evidence/renaissance/replay/record-frames/timing.txt').read_text().splitlines()
print('timing lines',len(t),'duration_sum',sum(float(x.split()[1]) for x in t if x.startswith('duration')))
print('last files',[(f.name,f.stat().st_size) for f in files[-3:]])
