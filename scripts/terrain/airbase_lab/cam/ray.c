// orthographic / perspective voxel ray caster.  shapes: 0 air 1 full 2 bottom slab 3 top slab 4 cross plant 5 carpet 6 post 7 water 8 bars/pane 9 leaves 10 glass
#include <stdint.h>
#include <math.h>
#include <stdlib.h>
typedef struct {int nx,ny,nz; const int16_t*W; const uint8_t*shape; const float*rgb; const uint8_t*tint; const float*G; const float*Fo; const float*Wa;} Vol;
static inline uint32_t hsh(int x,int y,int z){uint32_t h=x*374761393u+y*668265263u+z*2147483647u; h=(h^(h>>13))*1274126177u; return h^(h>>16);}
static inline float rnd(int x,int y,int z){return (hsh(x,y,z)&0xffff)/65536.0f;}
// returns 1 if hit; fills t, face(0 x,1 y,2 z), sign, cell
static int box(const float*o,const float*d,const float*lo,const float*hi,float t0,float t1,float*th,int*ax){
  float a=t0-1e-4f,b=t1+1e-4f;int k=-1;
  for(int i=0;i<3;i++){ if(fabsf(d[i])<1e-9f){ if(o[i]<lo[i]||o[i]>hi[i]) return 0; continue;}
    float u=(lo[i]-o[i])/d[i],v=(hi[i]-o[i])/d[i]; if(u>v){float q=u;u=v;v=q;}
    if(u>a){a=u;k=i;} if(v<b)b=v; if(a>b) return 0; }
  *th=a; *ax=k; return 1; }
typedef struct {int hit; float t; int ax; int x,y,z; int id; float wlen; int wx,wz; float twater; int wax;} Hit;
static void trace(const Vol*v,const float*o0,const float*d,float tmax,int shadow,Hit*h){
  float o[3]={o0[0],o0[1],o0[2]}; float t=0; h->hit=0; h->wlen=0; h->twater=-1;
  float dim[3]={v->nx,v->ny,v->nz};
  // enter volume
  float a=0,b=tmax; int eax=1;
  for(int i=0;i<3;i++){ if(fabsf(d[i])<1e-9f){ if(o[i]<0||o[i]>=dim[i]) return; continue;}
    float u=(0-o[i])/d[i],w=(dim[i]-o[i])/d[i]; if(u>w){float q=u;u=w;w=q;} if(u>a){a=u;eax=i;} if(w<b)b=w; if(a>b) return; }
  t=a+1e-4f; int c[3]; for(int i=0;i<3;i++){ c[i]=(int)floorf(o[i]+d[i]*t); if(c[i]<0)c[i]=0; if(c[i]>=(int)dim[i])c[i]=(int)dim[i]-1; }
  int st[3]; float dt[3],nt[3]; for(int i=0;i<3;i++){ if(d[i]>1e-9f){st[i]=1;dt[i]=1/d[i];nt[i]=(c[i]+1-o[i])/d[i];} else if(d[i]<-1e-9f){st[i]=-1;dt[i]=-1/d[i];nt[i]=(c[i]-o[i])/d[i];} else {st[i]=0;dt[i]=1e30f;nt[i]=1e30f;} }
  int ax=eax; float tin=t;
  while(tin<b){
    int k= nt[0]<nt[1]?(nt[0]<nt[2]?0:2):(nt[1]<nt[2]?1:2); float tout=nt[k];
    int id=v->W[(size_t)c[1]*v->nz*v->nx+(size_t)c[2]*v->nx+c[0]]; int s=v->shape[id];
    if(s){
      if(s==7){ if(!shadow){ if(h->twater<0){h->twater=tin;h->wx=c[0];h->wz=c[2];h->wax=ax;} h->wlen+=tout-tin; } else { h->wlen+=tout-tin; if(h->wlen>9){h->hit=1;return;} } }
      else if(s==1){ h->hit=1;h->t=tin;h->ax=ax;h->x=c[0];h->y=c[1];h->z=c[2];h->id=id;return; }
      else if(s==9){ // leaves: 12% holes per sub cell
        float px=o[0]+d[0]*tin,py=o[1]+d[1]*tin,pz=o[2]+d[2]*tin; uint32_t q=hsh((int)floorf(px*4+1e-3f),(int)floorf(py*4+1e-3f),(int)floorf(pz*4+1e-3f));
        if((q&15)>1){ h->hit=1;h->t=tin;h->ax=ax;h->x=c[0];h->y=c[1];h->z=c[2];h->id=id;return; } }
      else if(s==4){ // cross plant: two diagonal planes
        float best=1e30f; for(int m=0;m<2;m++){ // plane x-z=0 or x+z=1 in local
            float ox=o[0]-c[0],oz=o[2]-c[2]; float den= m?d[0]+d[2]:d[0]-d[2]; if(fabsf(den)<1e-6f) continue; float num= m?1-ox-oz:oz-ox; float tt=num/den; if(tt<tin||tt>tout) continue;
            float ly=o[1]+d[1]*tt-c[1],lx=ox+d[0]*tt; int u=(int)(lx*8),w=(int)(ly*8); uint32_t q=hsh(c[0]*8+u,w+c[1]*0,c[2]*8+m*4);
            uint32_t col=hsh(c[0]*8+u,7,c[2]*8+m*4); float hh=0.35f+0.6f*((col&255)/255.f); if((col>>8&3)==0) continue; if(ly<hh && tt<best) best=tt; }
        if(best<1e29f){ h->hit=1;h->t=best;h->ax=1;h->x=c[0];h->y=c[1];h->z=c[2];h->id=id;return; } }
      else { float lo[3]={c[0],c[1],c[2]},hi[3]={c[0]+1.f,c[1]+1.f,c[2]+1.f}; int n=1; float L2[3],H2[3];
        if(s==2)hi[1]=c[1]+.5f; else if(s==3)lo[1]=c[1]+.5f; else if(s==5)hi[1]=c[1]+.07f; else if(s==6){lo[0]+=.31f;lo[2]+=.31f;hi[0]-=.31f;hi[2]-=.31f;} else if(s==8){lo[0]+=.44f;hi[0]-=.44f; n=2; L2[0]=c[0];L2[1]=c[1];L2[2]=c[2]+.44f;H2[0]=c[0]+1;H2[1]=c[1]+1;H2[2]=c[2]+.56f;}
        float th;int kk; float best=1e30f;int bk=1; if(box(o,d,lo,hi,tin,tout,&th,&kk)){best=th;bk=kk;} if(n==2&&box(o,d,L2,H2,tin,tout,&th,&kk)&&th<best){best=th;bk=kk;}
        if(best<1e29f){ if(bk<0)bk=ax; if(s==8){ // bars: gaps
              float py=o[1]+d[1]*best, px=o[0]+d[0]*best+o[2]+d[2]*best; if(((int)floorf(px*8)&1)&&((int)floorf(py*2)&1||1)) goto next; }
            h->hit=1;h->t=best;h->ax=bk;h->x=c[0];h->y=c[1];h->z=c[2];h->id=id;return; } }
    }
    next:
    tin=tout; ax=k; c[k]+=st[k]; nt[k]+=dt[k]; if(c[k]<0||c[k]>=(int)dim[k]) return;
  }
}
void render(int nx,int ny,int nz,const int16_t*W,const uint8_t*shape,const float*rgb,const uint8_t*tint,const float*G,const float*Fo,const float*Wa,
            int w,int hh,const float*cam /*o3,fwd3,right3,up3*/,float fov,int ortho,float span,const float*sun,float fog,float*out,float*depth,int*cell){
  Vol v={nx,ny,nz,W,shape,rgb,tint,G,Fo,Wa};
  for(int j=0;j<hh;j++) for(int i=0;i<w;i++){
    float a=((i+.5f)/w*2-1),b=(1-(j+.5f)/hh*2)*hh/w; float o[3],d[3];
    if(ortho){ for(int k=0;k<3;k++){o[k]=cam[k]+cam[6+k]*a*span+cam[9+k]*b*span; d[k]=cam[3+k];} }
    else { float s=tanf(fov*.5f); for(int k=0;k<3;k++){o[k]=cam[k]; d[k]=cam[3+k]+cam[6+k]*a*s+cam[9+k]*b*s;} float n=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); for(int k=0;k<3;k++)d[k]/=n; }
    Hit h; trace(&v,o,d,5000,0,&h); float*p=out+3*(j*w+i); float sky[3]={150,190,235}; depth[j*w+i]=1e9; int*q=cell+4*(j*w+i); q[0]=q[1]=q[2]=q[3]=-1;
    if(!h.hit&&h.twater<0){ for(int k=0;k<3;k++)p[k]=sky[k]; continue; }
    float c[3]={60,70,90}; float t=h.hit?h.t:h.twater; 
    if(h.hit){ q[0]=h.x;q[1]=h.y;q[2]=h.z;q[3]=h.id; const float*r=rgb+3*h.id; int tt=tint[h.id]; const float*T= tt==1?G+3*(h.z*nx+h.x):tt==2?Fo+3*(h.z*nx+h.x):0; float m= tt==1?.62f:.52f;
      for(int k=0;k<3;k++) c[k]= T? T[k]*m : r[k];
      // side of grass block = dirt colour under the top third
      int sh=shape[h.id]; if(tt==1&&sh==1&&h.ax!=1){ float py=o[1]+d[1]*h.t-h.y; if(py<.8f){c[0]=134;c[1]=96;c[2]=67;} }
      float hp[3]={o[0]+d[0]*h.t,o[1]+d[1]*h.t,o[2]+d[2]*h.t}; float nse=.92f+.16f*rnd((int)floorf(hp[0]*4+1e-3f),(int)floorf(hp[1]*4+1e-3f),(int)floorf(hp[2]*4+1e-3f));
      float shade= h.ax==1? (d[1]<0?1.f:.5f) : h.ax==0? .68f:.82f; if(sh==4)shade=.95f;
      // sun shadow
      float so[3]; for(int k=0;k<3;k++) so[k]=hp[k]-d[k]*2e-3f; so[h.ax<0?1:h.ax]-= (d[h.ax<0?1:h.ax]>0?1:-1)*2e-3f; Hit s; trace(&v,so,sun,160,1,&s); float lit=s.hit?.62f:1.f;
      float under=1; if(h.twater>=0){ under=1; }
      for(int k=0;k<3;k++) c[k]*=shade*nse*(h.twater>=0?1:lit)*1.18f*under;
    }
    if(h.twater>=0){ const float*T=Wa+3*(h.wz*nx+h.wx); float len=h.hit?(h.t-h.twater):40; float f=1-expf(-len*.13f); if(!h.hit)f=1; f=.35f+.65f*f; float dk=.80f-.42f*(1-expf(-len*.05f)); for(int k=0;k<3;k++) c[k]=c[k]*(1-f)+T[k]*dk*f; t=h.twater; if(h.wax!=1) for(int k=0;k<3;k++) c[k]*=.9f; if(!h.hit){q[0]=h.wx;q[1]=0;q[2]=h.wz;q[3]=-2;} }
    depth[j*w+i]=t; float fg= fog>0? 1-expf(-t*fog):0; for(int k=0;k<3;k++) p[k]=c[k]*(1-fg)+sky[k]*fg;
  }
}
