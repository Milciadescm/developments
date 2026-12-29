// cesta scalping en ticks. args: archivo_lista escala modo...
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <deque>
#include <string>
#include <fstream>
#include <algorithm>
using namespace std; typedef long long L; struct T{L t;double a,b;};
struct Cfg{int sig;int W;double tg,st;int maxs;int grid;double mult;};
int main(int c,char**v){ double sc=atof(v[2]),k=atof(v[3]),com=atof(v[4]); ifstream f(v[1]); string p; vector<vector<T>> D; vector<string> nm;
 while(getline(f,p)){FILE*q=fopen(p.c_str(),"rb"); fseek(q,0,2); L n=ftell(q)/24; rewind(q); vector<L> x(n*3); if(fread(x.data(),8,n*3,q)){} fclose(q); vector<T> d(n); for(L i=0;i<n;i++){double a=x[3*i+1]/sc,b=x[3*i+2]/sc,m=(a+b)/2,s=(a-b)/2*k; d[i]={x[3*i],m+s,m-s};} D.push_back(d); nm.push_back(p);}
 // unidad = spread mediano real (sin k)
 vector<double> sp; for(auto&d:D)for(size_t i=0;i<d.size();i+=50)sp.push_back((d[i].a-d[i].b)); nth_element(sp.begin(),sp.begin()+sp.size()/2,sp.end()); double U=atof(v[5]); 
 vector<Cfg> C; for(int s=0;s<5;s++)for(int W:{60,300,900})for(int g:{0,1})for(auto z:{pair<double,double>{.5,.5},{.5,2},{1,1},{1,4},{2,2},{2,6}})for(int ms:{60,600}){ if(g&&z.second<2)continue; C.push_back({s,W,z.first,z.second,ms,g,1});}
 for(auto&g:C){ double S0=0,S2=0;L n=0,w=0;double dur=0; vector<double> dia,dn; double wS=0,lS=0; srand(1);
  for(auto&d:D){ double ds=0;int dc=0; deque<L> mx,mn; size_t i=0,lo=0; L libre=0; double pH=0,pL=0; int est=0;L tb=0; size_t N=d.size();
   auto mid=[&](size_t j){return(d[j].a+d[j].b)/2;};
   for(i=1;i<N;i++){ L t=d[i].t; if(t-d[i-1].t>120000){mx.clear();mn.clear();lo=i;est=0;libre=t+g.W*1000;}
    while(lo<i&&d[lo].t<t-g.W*1000L){ if(!mx.empty()&&mx.front()==(L)lo)mx.pop_front(); if(!mn.empty()&&mn.front()==(L)lo)mn.pop_front(); lo++; }
    double m=mid(i); int dir=0; double H=mx.empty()?m:mid(mx.front()),Lw=mn.empty()?m:mid(mn.front()); bool ok=t>=libre&&t-d[lo].t>g.W*900L;
    if(ok){ bool nh=m>H,nl=m<Lw; 
      if(g.sig==0){ if(nh)dir=1; else if(nl)dir=-1; }                         // romper y seguir
      if(g.sig==1){ if(nh)dir=-1; else if(nl)dir=1; }                         // contra el extremo
      if(g.sig==2||g.sig==3){ if(est==0){ if(nh){est=-1;pH=H;tb=t;} else if(nl){est=1;pL=Lw;tb=t;} } else { if(t-tb>30000)est=0; else if(est==-1&&m<pH-.5*U){dir=-1;est=0;} else if(est==1&&m>pL+.5*U){dir=1;est=0;} } if(g.sig==3&&dir){ double mv=m-mid(lo); if(mv*dir<0)dir=0; } } // barrida y regreso (3: a favor del tramo)
      if(g.sig==4){ if(rand()%400==0)dir=rand()%2?1:-1; } }
    while(!mx.empty()&&mid(mx.back())<=m)mx.pop_back(); mx.push_back(i); while(!mn.empty()&&mid(mn.back())>=m)mn.pop_back(); mn.push_back(i);
    if(!dir)continue;
    size_t j=i; while(j<N&&d[j].t<t+200)j++; if(j>=N)break; // 0.2 s de retraso
    int q=g.grid?1:5; double e=dir>0?d[j].a:d[j].b, sum=e*q, ult=e; L t0=d[j].t; double r=0; size_t z=j; bool fin=false;
    for(z=j+1;z<N;z++){ double x=dir>0?d[z].b:d[z].a; r=(x*q-sum)*dir-com*q; double paso=g.st/5*U; 
       if(g.grid&&q<5&&(ult-(dir>0?d[z].a:d[z].b))*dir>=paso){ double y=dir>0?d[z].a:d[z].b; sum+=y;q++;ult=y; continue; }
       if(r>=g.tg*U*5||r<=-g.st*U*5||d[z].t-t0>g.maxs*1000L||d[z].t-d[z-1].t>120000){ size_t y=z; while(y<N-1&&d[y].t<d[z].t+200)y++; x=dir>0?d[y].b:d[y].a; r=(x*q-sum)*dir-com*q; z=y; fin=true; break; } }
    if(!fin){ z=N-1; r=((dir>0?d[z].b:d[z].a)*q-sum)*dir-com*q; }
    r/=5; ds+=r;dc++;n++;S0+=r;S2+=r*r; if(r>0){w++;wS+=r;}else lS+=r; dur+=(d[z].t-t0)/1000.; libre=d[z].t+1000;
   }
   dia.push_back(ds);dn.push_back(dc);
  }
  double a=0,b=0,h1=0,h2=0; for(size_t q=0;q<dia.size();q++){a+=dia[q];b+=dia[q]*dia[q];(q<dia.size()/2?h1:h2)+=dia[q];} double M=a/dia.size(),sd=sqrt(b/dia.size()-M*M); if(n<100)continue;
  printf("%d %d %g %g %d %d n %lld win %.1f med %.4f t %.2f h1 %.1f h2 %.1f seg %.0f gan %.3f perd %.3f\n",g.sig,g.W,g.tg,g.st,g.maxs,g.grid,n,100.*w/n,S0/n,M/sd*sqrt((double)dia.size()),h1,h2,dur/n,w?wS/w:0,n>w?lS/(n-w):0);
 } fprintf(stderr,"dias %zu spread mediano %.3f\n",D.size(),sp[sp.size()/2]); }
