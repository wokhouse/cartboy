from pathlib import Path
import csv, openpyxl
p=Path(__file__).resolve().parent
for name,tabs in [('bom',['bom','requirements','cost','sourcing','acceptance','pin-budget','load','thermistor','commercial-delta']),('non-passive-bom',['non-passive-bom'])]:
 w=openpyxl.Workbook();w.remove(w.active);expected=[]
 for tab in tabs:
  with (p/(tab+'.csv')).open(newline='') as f:rows=list(csv.reader(f))
  expected.append(rows);s=w.create_sheet(tab);s.freeze_panes='B2'
  for row in rows:s.append(row)
  s.auto_filter.ref=s.dimensions
  for c in s.columns:s.column_dimensions[c[0].column_letter].width=min(62,max(len(str(v.value)) for v in c)+3)
 dest=p/(name+'.xlsx');w.save(dest);r=openpyxl.load_workbook(dest,data_only=True);assert len(r.worksheets)==len(expected)
 for s,rows in zip(r.worksheets,expected):assert [[str(x or '') for x in line] for line in s.values]==rows
 print(name,len(expected),'sheets matched CSV')
