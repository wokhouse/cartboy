"""Render review workbooks, never placement or order files. Run check.py afterward."""
import csv, json, math, textwrap
from pathlib import Path
from decimal import Decimal as D
import xlsxwriter as xl
from xlsxwriter.utility import xl_col_to_name as col

root = Path(__file__).resolve().parent

def read(name):
    with (root/name).open(newline='',encoding='utf8') as f:
        return list(csv.DictReader(f))

holds=read('holds.csv')
prices=read('five-board-cost.csv')
refs=json.loads((root/'evidence.json').read_text())
colors=['#122B38','#087568','#E9F4F3','#EDF2F6','#A34517','#FFF0DC','#465D6A','#FFFFFF','#185C8B']
navy,green,mint,light,rust,cream,slate,white,blue=colors
money='#,##0.0000;[Red](#,##0.0000);0.0000'

def amount(rs,key,cur):
    return float(sum(D(x[key]) for x in rs if x['currency']==cur and x[key]))

def render(short):
    stem='non-passive-bom' if short else 'core-bom'
    data=read(stem+'.csv')
    main=[r for r in data if r['jlc_code']]
    parts=[r for r in data if r['kind']=='external']
    ids={r['jlc_code'] for r in main}
    groups=[p for p in prices if p['jlc_code'] in ids]
    b=xl.Workbook(str(root/(stem+'.xlsx')),{'strings_to_formulas':False,'strings_to_urls':False})
    b.set_properties({'title':'gameyboy-cart • stage 1 / r1 • engineering review','author':'gameyboy-cart'})
    def fmt(**style):
        return b.add_format(dict({'font_name':'Calibri','font_size':11,'font_color':navy,'valign':'vcenter'},**style))
    title=fmt(bg_color=navy,font_color=white,bold=True,font_size=17,indent=1)
    subtitle=fmt(bg_color=cream,font_color=rust,font_size=11,bold=True,indent=1,text_wrap=True)
    hdr=fmt(bg_color=green,font_color=white,bold=True,indent=1,text_wrap=True)
    link=fmt(font_color=blue,underline=1,indent=1)
    text=fmt(text_wrap=True,indent=1)
    tint=fmt(text_wrap=True,indent=1,bg_color=light)
    paragraph=fmt(text_wrap=True,indent=1,font_color=slate)
    active=fmt(bg_color=cream,font_color=rust,text_wrap=True,indent=1,bold=True)
    num=fmt(num_format='0',align='center',font_color=blue)
    cash=fmt(num_format=money,font_color=blue,align='right',indent=1)
    calc=fmt(num_format=money,font_color=green,bg_color=mint,align='right',indent=1)
    calcint=fmt(num_format='0',font_color=green,bg_color=mint,align='center')
    big=fmt(bg_color=mint,font_color=green,font_size=13,num_format=money,align='right',indent=1,bold=True)
    bigi=fmt(bg_color=mint,font_color=green,font_size=13,num_format='0',align='center',bold=True)
    def tab(name,heading,widths,strap=None,header=None,freeze=1):
        sh=b.add_worksheet(name); sh.hide_gridlines(2);sh.set_tab_color(green if name!='Holds' else rust)
        sh.set_landscape();sh.set_paper(8);sh.fit_to_pages(1,0);sh.set_zoom(85 if name!='Review' else 95)
        sh.set_footer('&Lgameyboy-cart  /  stage 1  /  r1&Cengineering review only&R&P of &N');sh.set_margins(.24,.24,.42,.48)
        for a,v in enumerate(widths):sh.set_column(a,a,v)
        sh.merge_range(0,0,0,len(widths)-1,heading,title);sh.set_row(0,37)
        if strap:sh.merge_range(1,0,1,len(widths)-1,strap,subtitle);sh.set_row(1,32)
        if header:
            sh.write_row(2,0,header,hdr);sh.set_row(2,35);sh.freeze_panes(3,freeze);sh.repeat_rows(0,2)
        return sh
    def lineheight(vals,widths):
        return min(190,max([35]+[8+16*len(textwrap.wrap(str(v),max(int(w*.87)-3,6))) for v,w in zip(vals,widths)]))
    def summ(r,k,t,o):
        f={'qty_per_board':'B','board_amount':'E','five_amount':'F'}[k]
        if k=='qty_per_board':return f'=SUM({t}!{f}4:{f}{len(o)+3})'
        return f'=SUMIF({t}!D4:D{len(o)+3},"{r}",{t}!{f}4:{f}{len(o)+3})'
    dashboard=tab('Review','gameyboy-cart     /     stage 1     •     r1     /     '+('non-passive review' if short else 'engineering BOM'),[34,13,14,17,18,25], 'HOLD   /   not for ordering. U5 factory process, pack limits, USB behavior and independent stops remain unverified.')
    dashboard.write_row(3,0,['priced scope','qty / unit','currency','per unit','five units','basis'],hdr);dashboard.set_row(3,27)
    for row,(desc,cur,t,rs,why) in enumerate([('JLCPCB • '+('non-passives' if short else 'electronics'),'USD','Board',main,'includes held lines'),('Pack + connector parts','USD','External',parts,'excludes labor'),('Socket kit','GBP','External',parts,'listing only')],4):
        dashboard.write(row,0,desc,tint);dashboard.set_row(row,32)
        if t=='Board':dashboard.write_formula(row,1,summ(cur,'qty_per_board',t,rs),bigi,sum(int(x['qty_per_board']) for x in rs))
        else:dashboard.write_formula(row,1,f'=SUMIF({t}!D4:D{len(rs)+3},"{cur}",{t}!B4:B{len(rs)+3})',bigi,sum(int(x['qty_per_board'])for x in rs if x['currency']==cur))
        dashboard.write(row,2,cur,text)
        for j,k in enumerate(['board_amount','five_amount'],3):dashboard.write_formula(row,j,summ(cur,k,t,rs),big,amount(rs,k,cur))
        dashboard.write(row,5,why,paragraph)
    dashboard.write(7,0,'Priced USD subtotal',hdr);dashboard.write(7,2,'USD',hdr);dashboard.set_row(7,32)
    for j,k in enumerate(['board_amount','five_amount'],3):dashboard.write_formula(7,j,'='+col(j)+'5+'+col(j)+'6',big,amount(data,k,'USD'))
    dashboard.merge_range('A10:F10','17 dec 2026 PT   /   five-board price bands   /   GBP remains separate',hdr);dashboard.set_row(9,26)
    notes=[('Controller','CH32X035G8R6 only. Native USB and bare service pads. No RP or game hardware in this revision.'),('Board',f'{len(ids)} unique JLCPCB codes. Counts are proposed placements, not a netlist. See the Stock sheet for pooled consumption tiers.'),('External','The CU-J484 pack is $24.48 each at five, $25.24 singly. Housing and contacts are separate. Blank prices are unknown.'),('Holds','U5 is priced for comparison only. No hand-fitting. Every gate must close before order. A catalog entry is not a process guarantee.'),('Cost basis','No fabrication, assembly, feeder, inspection, freight, tax, lead sets, seals, retention or extra protection costs. Not a cash quote.'),('Scope','Passives are excluded here, not removed from the circuit. See core-bom.xlsx for all placements.' if short else 'Includes arrays as packages. Blue values are inputs; green values are formulas. Reprice from the catalog snapshot after quantity changes.'),('Traceability','IDs refer to rows in core-bom.csv. References are provisional. All rows in this view can be reconciled to the CSV. Sources includes public links.')]
    for j,(l,t)in enumerate(notes,10):
        dashboard.write(j,0,l,tint);dashboard.merge_range(j,1,j,5,t,paragraph);dashboard.set_row(j,40)
    for j,sh in enumerate(['Board','External','Stock','Holds','Sources']):dashboard.write_url(18,j,'internal:'+sh+'!A1',link,sh+' →')
    dashboard.set_row(18,27);dashboard.fit_to_pages(1,1)
    for nm,rs in [('Board',main),('External',parts)]:
        widths=[18,9,13,10,14,14,24,19,16,34,18,12,14,27,40,12,15]
        sh=tab(nm,nm.lower()+'    /    '+('JLCPCB placements' if nm=='Board' else 'final assembly only'),widths,'Per-unit amounts use five-board consumption tiers. Unpriced lines are not zero. All references are provisional.', ['ref','qty','each','ccy','per unit','five units','part','order code','block','function','state','gate','row','package','review note','supplier','source'],1)
        for j,r in enumerate(rs,3):
            line=j+1; fields=['refs','qty_per_board','unit_price','currency','board_amount','five_amount','mpn','order_code','block','role','state','gate','id','package','engineering_note'];vals=[r[k]for k in fields]
            sh.set_row(j,lineheight(vals,widths));bg=tint if j%2 else text
            for i,v in enumerate(vals):
                if not v:continue
                if i==1:sh.write_number(j,i,int(v),num)
                elif i==2:sh.write_number(j,i,float(v),cash)
                elif i in [4,5]:sh.write_formula(j,i,(f'=B{line}*C{line}' if i==4 else f'=E{line}*5'),calc,float(v))
                elif i==11:sh.write_url(j,i,'internal:Holds!A'+str(3+int(v[1:])),link,v)
                else:sh.write_string(j,i,v,active if i==10 and ('hold' in v) else bg)
            for jcol,url in [(15,r['supplier_url']),(16,r['sources'].split(' | ')[0])]:
                if url.startswith('https://'):sh.write_url(j,jcol,url,link,'open')
        sh.autofilter(2,0,len(rs)+2,len(widths)-1)
    widths=[15,24,33,9,11,14,15,15,14,14,14,13,19,17,13]
    sh=tab('Stock','JLCPCB   /   exact assembly code',widths,'Lower stock = smaller of two observations. Factory service still depends on the actual board and process.', ['code','part','proposed refs','qty','five qty','USD each','USD / unit','USD / five','search','detail','lower stock','loss','library','process','page'])
    for j,r in enumerate(groups,3):
        i=j+1;vals=[r[k]for k in ['jlc_code','mpn','refs','qty_per_board','qty_five','unit_usd','board_usd','five_usd','stock_search','stock_detail','stock_screen','loss','tier','process']];sh.set_row(j,lineheight(vals,widths))
        for a,v in enumerate(vals):
            if a in [4,6,7,10]:sh.write_formula(j,a,{4:f'=D{i}*5',6:f'=D{i}*F{i}',7:f'=E{i}*F{i}',10:f'=MIN(I{i},J{i})'}[a],calcint if a in [4,10]else calc,float(v))
            elif a in [3,5,8,9,11]:sh.write_number(j,a,float(v),cash if a==5 else num)
            else:sh.write_string(j,a,v,active if a==13 and v!='SMT Assembly' else (tint if j%2 else text))
        sh.write_url(j,14,r['supplier'],link,'JLCPCB')
    sh.autofilter(2,0,len(groups)+2,len(widths)-1)
    widths=[11,27,13,49,67,42];sh=tab('Holds','release    /    requirements, not extra devices',widths,'Each hold applies to the full design. Gate IDs link back to core-bom.csv even in the filtered view.', ['gate','area','state','unresolved','acceptance evidence','core IDs'])
    for j,g in enumerate(holds,3):
        vals=[g[k]for k in ['gate','area','disposition','reason','clear_only_after','items']];sh.set_row(j,lineheight(vals,widths));sh.write_row(j,0,vals,text if j%2 else tint);sh.write(j,2,'HOLD',active)
    sh.autofilter(2,0,len(holds)+2,len(widths)-1)
    sh=tab('Sources','evidence    /    component and interface checks',[9,65,16,33,39],'Original locators and supporting passages are in evidence.json. See Stock for all supplier links.', ['ID','reference','link','record','source host'])
    from urllib.parse import urlparse
    for j,s in enumerate(refs,3):
        sh.set_row(j,39);sh.write(j,0,s['id'],num);sh.write(j,1,s['title'],text);sh.write_url(j,2,s['url'],link,'source');sh.write(j,3,s['proof_kind'],tint);sh.write(j,4,urlparse(s['url']).netloc,text)
    sh.autofilter(2,0,len(refs)+2,4);b.close()

if __name__=='__main__':
    render(False);render(True)
