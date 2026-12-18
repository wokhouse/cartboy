"""Run from a disposable build. Measure the untouched previous plots with the new gates."""
import sys,hashlib,subprocess,collections,json,re
from pathlib import Path
import copper,legend
from cuts import check
from pattern import pattern
old=Path(sys.argv[1]).resolve()
assert __debug__ and hashlib.sha256((old/'SHA256SUMS').read_bytes()).hexdigest()=='e186d374e7113a24b65d75997a4f255db6458098486793ab4cfeaa981865e0eb'
subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
b=json.loads((old/'board.json').read_bytes());copper.F=legend.F=old/'review/film'
text=(old/'review/cart.kicad_pcb').read_text().split('(gr_text "')[1:]
sizes=[float(re.search(r'\(size [\d.]+ ([\d.]+)\)',s)[1]) for s in text]
print('old legend count, minimum height, under 40 mil',len(text),min(sizes),sum(s<1.016 for s in sizes))
for test,s in [(lambda:pattern(b),'maker span/center error'),(legend.legend,'line width, ink over drills'),(lambda:check(b,list(copper.read('gtp'))),'apertures differ')]:
    try:test()
    except AssertionError as ex:assert s in str(ex);print('expected rejection:',ex)
    else:raise AssertionError('old control did not reproduce: '+s)
subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
