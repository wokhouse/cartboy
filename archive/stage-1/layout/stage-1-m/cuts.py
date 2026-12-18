"""Compare individual plot apertures against dimensioned TI pattern examples, mm."""
from collections import defaultdict
from copper import sh, box, read, D, R, drills
import sys,math,json
import itertools

def check(data,paste):
    design={'U2':(21,.75,.75,[(-.47,-.47),(-.47,.47),(.47,-.47),(.47,.47)]),
            'U3':(11,1.38,.85,[(0,0)]),'U4':(11,1.13,.89,[(0,-.54),(0,.54)])}
    for r in ['U10','U11','U27','U28','U38']:design[r]=(15,1.38,.95,[(0,0)])
    results={};errors=[]
    for r,(n,w,h,centers) in design.items():
        p,=[q for q in data['pads']if q['ref']==r and q['pin']==n]
        x,y=p['x'],-p['y'];land=box(x-p['w']/2,y-p['h']/2,x+p['w']/2,y+p['h']/2)
        cuts=[q for q in paste if land.intersects(q)]
        expected=sorted((round(x+u,5),round(y+v,5),w,h)for u,v in centers)
        got=sorted((round(q.centroid.x,5),round(q.centroid.y,5),round(q.bounds[2]-q.bounds[0],5),round(q.bounds[3]-q.bounds[1],5))for q in cuts)
        if expected!=got or not all(land.buffer(1e-6).covers(q)for q in cuts):errors.append(r)
        results[r]={'apertures':len(cuts),'coverage_percent':round(sh.union_all(cuts).area/land.area*100,4)}
    print('exposed pad openings',results)
    assert not errors,('apertures differ',errors)
    return results
if __name__=='__main__':check(json.loads((D/'board.json').read_bytes()),list(read('gtp')))
