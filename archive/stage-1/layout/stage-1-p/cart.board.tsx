import "tscircuit"
import { Fragment } from "react"
import data from "./board.json"
import envelopes from "./envelopes.json"
import tracks from "./routes.json"

type Pad = {x:number,y:number,w:number,h:number,ref:string,pin:number,net:string,slot?:number[],ring?:boolean}
type Part = {x:number,y:number,code:string,mpn:string,pins:Record<string,string>,pads:number[],hold:boolean}
const parts:Record<string,Part>=data.parts
const pads:Pad[]=data.pads
const layers=["top","inner1","inner2","bottom"] as const
const at=(x:number,y:number)=>({pcbX:x-data.width/2,pcbY:data.height/2-y})
const target=(i:number)=>`.${pads[i].ref} > .pin${pads[i].pin}`
const bounds:Record<string,number[]>=envelopes.bounds
const fp=(r:string,p:Part)=>{
  const [x,y,u,v]=bounds[r]
  return <footprint insertionDirection={r==="J1"?"from_left":r==="J2"?"from_above":undefined}>
    {/* On J1, pegs cross a rectangular body and the shell overhangs the edge.
        Check the full shell and its pegs separately in envelopes.py and review.py. */}
    {r!=="J1" && <courtyardrect pcbX={(x+u)/2-p.x} pcbY={p.y-(y+v)/2} width={u-x+.26} height={v-y+.26} strokeWidth={.04}/>}
    {p.pads.map(idx=>{
  const q=pads[idx], pos={pcbX:q.x-p.x,pcbY:p.y-q.y,portHints:[`pin${q.pin}`]}
  if(q.slot) return <Fragment key={idx}><platedhole {...pos} shape="pill" holeWidth={q.slot[0]} holeHeight={q.slot[1]} outerWidth={q.w} outerHeight={q.h}/></Fragment>
  // The U5 annular contact has a north-side feed; the plotter expands the copper ring and segments paste.
  return <Fragment key={idx}><smtpad {...pos} shape="rect" width={q.w} height={q.h}/></Fragment>
})}</footprint>
}
const supply:Record<string,number[]>={U1:[6],U2:[10],U3:[10],U4:[5,8],U5:[3],U6:[6],U7:[8],U8:[5],U9:[4],U10:[14],U11:[14],U12:[5],U13:[14],U14:[14],U15:[5],U16:[5],U17:[6],U18:[5],U19:[14],U20:[14],U21:[5],U22:[4],U23:[14],U24:[14],U25:[14],U26:[5],U27:[14],U28:[14],U29:[14],U30:[14],U31:[14],U32:[5],U33:[5],U34:[6],U35:[6],U36:[14],U37:[14],U38:[14],U39:[14],U40:[5],U41:[14]}
const returns:Record<string,number[]>={U1:[7],U2:[8,13,16,17,18,21],U3:[5,11],U4:[3,9,11],U5:[4],U6:[4],U7:[4],U8:[8],U9:[2],U10:[7,15],U11:[7,15],U12:[2],U13:[7],U14:[7],U15:[2],U16:[2],U17:[2],U18:[3],U19:[7],U20:[7],U21:[2],U22:[2],U23:[7],U24:[7],U25:[7],U26:[3],U27:[7,15],U28:[7,15],U29:[7],U30:[7],U31:[7],U32:[2],U33:[2],U34:[2],U35:[2],U36:[7],U37:[7],U38:[7,15],U39:[7],U40:[2],U41:[7]}
function attrs(r:string,p:Part){
  const a:Record<string,{requiresPower?:boolean,requiresGround?:boolean,isPassive?:boolean}>={}
  for(const [k,v] of Object.entries(p.pins)){
    if(supply[r]?.includes(Number(k)))a["pin"+k]={requiresPower:true}
    else if(returns[r]?.includes(Number(k))&&v==="GND")a["pin"+k]={requiresGround:true}
    else if(/^(C|R|L[0-9]|TP|J|SW|X|F)/.test(r))a["pin"+k]={isPassive:true}
  }
  return a
}
// Every vertex is relative to the first component, not the first pin.
function path(start:number,ps:number[][]){
  const p=parts[pads[start].ref];const path=[]
  for(let i=0;i<ps.length;i++){
    const [x,y,l]=ps[i],pos={x:x-p.x,y:p.y-y}
    if(i+1<ps.length && ps[i+1][2]!==l){
      if (ps[i+1][0]!==x || ps[i+1][1]!==y) throw Error(`via translation at ${target(start)}`)
      path.push(pos,{...pos,via:true,fromLayer:layers[l],toLayer:layers[ps[i+1][2]]},pos);i++
    }else path.push(pos)
  }
  return path
}
export default ()=><board width={data.width} height={data.height} layers={4}
 minViaPadDiameter={0.56} minViaHoleDiameter={0.25} minTraceWidth={0.16}
 minTraceToPadEdgeClearance={0.15} minPadEdgeToPadEdgeClearance={0.15}
 pcbStyle={{viaHoleDiameter:0.25,viaPadDiameter:0.56}}>
 {data.holes.map(([x,y,d],i)=>d>5?<Fragment key={i}>
   <cutout shape="circle" radius={d/2} {...at(x,y)} />
   <keepout shape="circle" radius={16} layers={["top","bottom"]} {...at(x,y)} />
 </Fragment>:<Fragment key={i}><hole diameter={d} {...at(x,y)} /></Fragment>)}
 {Object.entries(parts).map(([r,p],i)=><Fragment key={r}><chip name={r} {...at(p.x,p.y)}
   schX={((i%12)-6)*18} schY={(6-Math.floor(i/12))*26}
   pinLabels={Object.fromEntries(Object.entries(p.pins).map(([k,v])=>["pin"+k, (v||"NC")+"_"+k]))}
   manufacturerPartNumber={p.mpn} supplierPartNumbers={p.code?{jlcpcb:[p.code]}:undefined}
   doNotPlace={!p.code||p.hold} pinAttributes={attrs(r,p)} footprint={fp(r,p)} /></Fragment>)}
 {tracks.map((t,i)=><Fragment key={i}><trace name={t.net+"_"+i} from={target(t.a)} to={target(t.b)}
   thickness={t.width} pcbPath={path(t.a,t.path)}/></Fragment>)}
</board>