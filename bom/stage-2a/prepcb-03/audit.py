from math import exp, log
for t in (10,45):
    r=10000*exp(3435*(1/(273.15+t)-1/298.15))
    print(t,'C, ohm, mV low/nom/high',r,*[r*i*k/1000 for i,k in [(36.5,.99),(38,1),(39.5,1.01)]])
for name,lo,mid,hi in [('cold entry',957.5,1007.5,1057.5),('cold exit',777.5,820,860),('hot entry',105,115,125),('hot exit',125,135,145)]:
    print(name,'C low/nom/high',*[1/(1/298.15+log(v/(10*i*k))/3435)-273.15 for v,i,k in [(hi,36.5,.99),(mid,38,1),(lo,39.5,1.01)]])
print('required direct cold min R, hot max R (ohm)',1.0575/36.5e-6,.105/39.5e-6)
cv=4.2*1.005
print('CV V',4.2*.995,cv,'margins mV',*[1000*(v-cv) for v in (4.2,4.25,4.275-.05)])
print('DPM V at CV high; remaining from 5 V',cv+.330,5-cv-.330)
print('logic V',3.3*.97,3.3*1.06,'SYS V',4.5*.98,4.5*1.02)
for grant,low,high in [(100,80,98),(500,450,498),(1100,995,1100)]:
    print('grant mA, external room, fast nominal ceiling without other demand',grant,grant-high,low/1.1)
print('500 mA example, deficit vs best and worst limit mA',550-498,550-450)
print('800 mA example at 5/3.8 V; W, JEDEC junction at 45 C', (5-3.8)*.8,45+68.3*(5-3.8)*.8)
for b in (2.75,3.15,3.7,4.2):
    print('loaded BAT V, ideal W through SYS, ideal R floor at 3.3V via SYS, gross V left for 3.3,4', b,b*3.125,3.3**2/(b*3.125),b-3.3,b-4)
for v,i in [(1.8,4),(3.3,3),(4,4)]:
    print('synthetic V,A,R,W,ideal source A at 3.7 and 4.2, typ switch drop V',v,i,v/i,v*i,v*i/3.7,v*i/4.2,.026*i)
print('3.3 V 3 A 3.7 V ideal loss budget via SYS W and required efficiency',3.7*3.125-3.3*3,3.3*3/(3.7*3.125))
print('4 A peak ripple pp boundary',2*(4.8-4),'1.8 V 4.2 V nominal ripple',(1.8*(1-1.8/4.2))/(.47*2.2))
