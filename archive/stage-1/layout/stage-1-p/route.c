// Deterministic four-layer routing helper. Coordinates in tenths of a mm.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define W 1301
#define H 841
#define M (W*H)
#define N (4*M)
#define BANDS 5
static const double rad[]={.8,1.1,1.6,2.6,4.0};
static uint8_t obs[BANDS][N],via[M];
static unsigned char near[M];
static int dist[N],prev[N],stamp[N],count;
static int step[8]={1,W+1,W,W-1,-1,-W-1,-W,1-W};
static int xs[8]={1,1,0,-1,-1,-1,0,1},ys[8]={0,1,1,1,0,-1,-1,-1};
static inline void set(uint8_t *v,int net){if (*v==0)*v=net;else if(*v!=net)*v=255;}
static inline int bad(uint8_t v,int net){return v&&v!=net;}
static inline int sq(int a){return a*a;}
// box with cylindrical expansion. reserve the full shaft on every layer.
static void mark(int net,int layer,double x,double y,double w,double h,double r,int kind){
 int left=fmax(0,x-w-r-8), right=fmin(W-1,x+w+r+8);
 int low=fmax(0,y-h-r-8), high=fmin(H-1,y+h+r+8);
 for(int j=low;j<=high;j++)for(int i=left;i<=right;i++){
   double a=fmax(0,fabs(x-i)-w),b=fmax(0,fabs(y-j)-h);
   double d=sqrt(a*a+b*b)-r; int t=j*W+i;
   if(kind==0&&net!=255&&d<8)near[t]++;
   if(d<2.8+1.68)set(via+t,(kind==0||kind==2)?255:net);
   if(kind==2 && d<4.55)set(via+t,255);
   if(layer==4)continue; /* via exclusion only */
   for(int n=0;n<BANDS;n++)if(d<rad[n]+1.64){
     if(layer<0) for(int l=0;l<4;l++)set(obs[n]+l*M+t,net);
     else set(obs[n]+layer*M+t,net);
   }
 }
}
typedef struct {int id,g,f;} Node;
static Node heap[N];static int size;
static void push(int i,int parent,int cost,int guess){
 stamp[i]=count;prev[i]=parent;dist[i]=cost;
 int pt=++size; if(pt>=N-1)abort();int f=cost+guess;
 while(pt>1 && heap[pt/2].f>f){heap[pt]=heap[pt/2];pt/=2;}
 heap[pt]=(Node){i,cost,f};
}
static int goalX,goalY;
static inline int score(int x,int y){int a=abs(x-goalX),b=abs(y-goalY);return (10*(a>b?a:b)+4*(a<b?a:b))*145/100;}
static unsigned short used[BANDS][N],vuse[M],vvuse[M],past[N],vpast[M];
static int penalty;static unsigned short same[M];
static int plan(int net,int start,int goal,int band,int gnd,int lane){
 if(bad(obs[band][start],net)||bad(obs[band][goal],net))return 0;
 count++;size=0;goalX=goal%W;goalY=goal/W;push(start,-1,0,0);
 int walks=0;
 while(size){Node top=heap[1],last=heap[size--];int p=1;
   while(p*2<=size){int k=2*p; if(k<size&&heap[k+1].f<heap[k].f)k++;if(heap[k].f>=last.f)break;heap[p]=heap[k];p=k;}heap[p]=last;
   int id=top.id,g=top.g;if(dist[id]!=g || stamp[id]!=count)continue;
   if(id==goal)return 1;
   if(++walks>7500000)return 0;
   int xy=id%M,l=id/M,x=xy%W,y=xy/W;
   for(int j=0;j<8;j++){
     int next=id+step[j],xx=x+xs[j],yy=y+ys[j];
     if(lane<0 && (yy>502 || xx<256))continue;
     if(lane==1 && (yy<499 || (xx>=245 && yy<507 && (xx>256 || yy>500))))continue;
     if(lane==2 && yy<507)continue;
     if(xx<9||xx>=W-9||yy<9||yy>=H-9||bad(obs[band][next],net))continue;
     int turn=prev[id]>=0&&prev[id]/M==l&&id-prev[id]!=step[j];
     int cost=g+((j&1)?14:10)+(turn?19:0)+(l==2?1:0)+past[next]+(used[band][next]?penalty:0);
     if(l==0 && near[next])cost+=near[next]*2;
     if(gnd&&l==3)cost-=1;
     if(stamp[next]!=count || cost<dist[next])push(next,id,cost,score(xx,yy)+(l?95:0));
   }
   if(!bad(via[xy],net)&&!same[xy]&&x>=11&&x<W-11&&y>=11&&y<H-11) for(int k=0;k<4;k++){
     if(k==l||k==1||k==2) continue;
     int next=k*M+xy,cost=g+(gnd?132:345)+15*near[xy]+vpast[xy]+((vuse[xy]||vvuse[xy])?penalty*5:0);
     if(bad(obs[band][next],net))continue;
     if(stamp[next]!=count||cost<dist[next])push(next,id,cost,score(x,y)+(k?95:0));
   }
 }
 return 0;
}

#define T 1000
#define MAXL 18000
typedef struct{int token,net,a,b,band,ground,lane,n,route[MAXL];} Trace;
static Trace list[T];
static int nt;
static void paint(int id,int layer,double r,int by,int viaType){
 int x=id%W,y=id%M/W;
 for(int j=-9;j<=9;j++)for(int i=-9;i<=9;i++){
   double d=sqrt(i*i+j*j)-r;int q=(j+y)*W+x+i;
   if(d<2.8+1.68){vuse[q]+=by;if(viaType)vvuse[q]+=by;}
   for(int n=0;n<BANDS;n++)if(d<rad[n]+1.68){if(layer<0){for(int k=0;k<4;k++)used[n][k*M+q]+=by;}else used[n][layer*M+q]+=by;}
 }
}
static inline int isvia(Trace *t,int j){return j>0&&t->route[j]/M!=t->route[j-1]/M;}
static void draw(Trace *t,int by){
 for(int j=0;j<t->n;j++){
   int id=t->route[j];paint(id,id/M,rad[t->band],by,0);
   if(isvia(t,j))paint(id,-1,2.8,by,1);
 }
}
static int check(Trace *t,int update){int clash=0;
 for(int j=0;j<t->n;j++){
  int id=t->route[j];int xy=id%M;
  if(used[t->band][id]){clash=1;if(update)past[id]+=210;}
  if(isvia(t,j)&&(vuse[xy]||vvuse[xy])){clash=1;if(update)vpast[xy]+=230;}
 }
 return clash;
}
static void setvia(Trace *t,int by){for(int j=1;j<t->n;j++)if(isvia(t,j)){
  int id=t->route[j]%M;
  for(int dy=-7;dy<=7;dy++)for(int dx=-7;dx<=7;dx++)if(dx*dx+dy*dy<=52)same[id+dy*W+dx]+=by;
}}
static int connect(Trace *t){
 int bw=t->band;
 while(bw>=0&&!plan(t->net,t->a,t->b,bw,t->ground,t->lane))bw--;
 if(bw<0){fprintf(stderr,"open %d net %d\n",t->token,t->net);return 0;}
 t->band=bw;t->n=0;
 for(int i=t->b;i!=-1;i=prev[i]){if(t->n>=MAXL)abort();t->route[t->n++]=i;}
 return 1;
}
int main(){int np;
 if(scanf("%d %d",&np,&nt)!=2||nt>T)return 1;
 for(int i=0;i<np;i++){
   int net,l;double x,y,w,h,r;
   if(scanf("%d%d%lf%lf%lf%lf%lf",&net,&l,&x,&y,&w,&h,&r)!=7)return 1;
   mark(net,l,x,y,w,h,r,0);
 }
 int nets[255]={0},ord[255]={0},nn=0;
 for(int i=0;i<nt;i++){
   int token,net,x,y,X,Y,b,gnd,lane;
   if(scanf("%d%d%d%d%d%d%d%d%d",&token,&net,&x,&y,&X,&Y,&b,&gnd,&lane)!=9)return 1;
   if(!nets[net]++)ord[nn++]=net;
   list[i]=(Trace){.token=token,.net=net,.a=y*W+x,.b=Y*W+X,.band=b,.ground=gnd,.lane=lane};
 }
 int best=10000;
 for(int pass=0;pass<110;pass++){
  penalty=30+pass*11;
  for(int idx=0;idx<nn;idx++){
   int net=ord[(idx+5*pass+1)%nn];
   for(int i=0;i<nt;i++)if(list[i].net==net){draw(list+i,-1);setvia(list+i,1);}
   for(int i=0;i<nt;i++)if(list[i].net==net){Trace *t=list+i;setvia(t,-1);
     if(!t->n||check(t,0)){if(!connect(t))return 3;}
     setvia(t,1);
   }
   for(int i=0;i<nt;i++)if(list[i].net==net){setvia(list+i,-1);draw(list+i,1);}
  }
  int badlist[T],num=0;
  for(int idx=0;idx<nn;idx++){
   int net=ord[idx];for(int i=0;i<nt;i++)if(list[i].net==net)draw(list+i,-1);
   for(int i=0;i<nt;i++)if(list[i].net==net&&check(list+i,1))badlist[num++]=list[i].token;
   for(int i=0;i<nt;i++)if(list[i].net==net)draw(list+i,1);
  }
  fprintf(stderr,"pass %d conflicts %d",pass,num);for(int j=0;j<num&&j<8;j++)fprintf(stderr," %d",badlist[j]);fprintf(stderr,"\n");
  if(num<best){best=num;FILE *out=fopen("paths.tmp","w");
   for(int i=0;i<nt;i++){
    Trace *t=list+i;fprintf(out,"%d %d",t->token,t->band);
    for(int j=0;j<t->n;j++){
     int id=t->route[j];if(j&&j<t->n-1&&t->route[j+1]-id==id-t->route[j-1])continue;
     fprintf(out," %d,%d,%d",id%W,(id%M)/W,id/M);
    }fprintf(out,"\n");
   }fclose(out);
  }
  if(num==0)return 0;
 }
 return 4;
}