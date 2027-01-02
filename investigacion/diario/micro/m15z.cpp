#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <map>
#include <cstring>
using namespace std;
struct B{int y,m,d,h;long day;double o,hi,lo,c;long k;};
int main(int n,char**v){FILE*f=fopen(v[1],"r");double cost=atof(v[2]);char l[300];vector<B>b;fgets(l,300,f);
 while(fgets(l,300,f)){B x;int mi,s;char z[16];if(sscanf(l,"%d-%d-%d %d:%d:%d%15[^,],%lf,%lf,%lf,%lf",&x.y,&x.m,&x.d,&x.h,&mi,&s,z,&x.o,&x.hi,&x.lo,&x.c)<11)continue;int Y=x.y-(x.m<3),M=x.m<3?x.m+12:x.m;long J=365L*Y+Y/4-Y/100+Y/400+(153*(M-3)+2)/5+x.d;x.day=J;x.k=J*288+x.h*12+mi/5;if(x.y>=2017)b.push_back(x);}
 int N=b.size();vector<double>A(N);double a=0;for(int i=1;i<N;i++){double t=fmax(b[i].hi,b[i-1].c)-fmin(b[i].lo,b[i-1].c);a=i<200?a+(t-a)/(i+1):a+(t-a)/200;A[i]=a;}
 vector<double>E(N);double e=b[0].c;for(int i=0;i<N;i++){e+=(b[i].c-e)/800;E[i]=e;}
 for(int sig:{1})for(int W:{2,4,6,8,12})for(int g:{0,1})for(int hr:{0})for(auto p:{pair<double,double>{2.4,2.4},{3,3},{3.6,3.6},{4.8,4.8},{6,6},{3.6,5.4}}){if(g&&p.second<3)continue;
  map<long,double>D;map<int,double>YR,YN;map<int,int>YC;double bal=2500,pk=2500,dd=0;int c=0,w=0,c1=0,c2=0;double s1=0,s2=0,sw=0,sl=0,sr=0;int lib=0;
  for(int i=W+300;i<N-1;i++){if(i<lib)continue;if(hr&&(b[i].h<13||b[i].h>=20))continue;double H=-1e18,L=1e18;for(int j=i-W;j<i;j++){if(b[j].hi>H)H=b[j].hi;if(b[j].lo<L)L=b[j].lo;}
   int d=0;bool su=b[i].hi>H&&b[i].c<H,sd=b[i].lo<L&&b[i].c>L; if(sig==0||sig==1){if(su&&!sd)d=-1;if(sd&&!su)d=1;}else{if(b[i].c>H)d=1;if(b[i].c<L)d=-1;}
   if(sig%2==1&&d*(b[i].c-E[i])<0)d=0; if(!d||b[i+1].k-b[i].k>3)continue;
   double at=A[i],T=p.first*at,St=p.second*at,en=b[i+1].o,avg=en,r=0;int q=g?1:5;double paso=St/5;double stp=en-d*St;int j=i+1;bool fin=false;
   for(;j<N&&j<i+1+48;j++){ if(b[j].k-b[j-1].k>6&&j>i+1){r=q*(b[j].o-avg)*d;fin=true;break;}
     double ad=d>0?b[j].lo:b[j].hi,fa=d>0?b[j].hi:b[j].lo; int q0=q; double av0=avg;
     while(g&&q<5&&(en-q*paso*d-ad)*d>=0){double y=en-q*paso*d;avg=(avg*q+y)/(q+1);q++;}
     if((stp-ad)*d>=0){double x=(b[j].o-stp)*d<0?b[j].o:stp;r=q*(x-avg)*d;fin=true;break;}
     if(q==q0&&(fa-avg)*d*q>=T*5){r=T*5;fin=true;break;} }
   if(!fin){j=min(j,N-1);r=q*(b[j].c-avg)*d;} {int rl=0;for(int z=i+2;z<=j&&z<N;z++)if(b[z].h==21&&b[z-1].h!=21)rl++;r-=q*en*(cost+rl*atof(v[3]));} r/=5; r/=1; c++;sr+=r;D[b[i].day]+=r/at;YR[b[i].y]+=r/St;YC[b[i].y]++;if(n>4&&W==4&&p.first==3.6&&p.second==3.6)fprintf(stderr,"%d %d %ld %d %.6f %.2f %.2f %d\n",g,i,b[i].day,b[i].y,r/St,St,en,j-i);bal*=1+.005*r/St;pk=fmax(pk,bal);dd=fmax(dd,1-bal/pk); if(r>0){w++;sw+=r;}else sl+=r; bool h1=b[i].y<2025||(b[i].y==2025&&(b[i].m<8||(b[i].m==8&&b[i].d<19)));if(h1){s1+=r;c1++;}else{s2+=r;c2++;} lib=j+1;}
  if(c<100||p.first<1.7)continue;double m=0,q2=0;for(auto&z:D){m+=z.second;q2+=z.second*z.second;}double nn=D.size();m/=nn;double t=m/sqrt(q2/nn-m*m)*sqrt(nn);
  printf("dd %.0f%% bal %.0f ",dd*100,bal);for(auto&z:YR)printf("%d:%+.3fR(%d) ",z.first,z.second/YC[z.first],YC[z.first]);printf("%.2f sig%d W%d g%d hr%d %g/%g n/anio %.0f win %.0f med %.3f h1 %.3f h2 %.3f gan %.2f perd %.2f\n",t,sig,W,g,hr,p.first,p.second,c/4.1,100.*w/c,sr/c,c1?s1/c1:0,c2?s2/c2:0,w?sw/w:0,c>w?sl/(c-w):0);}
}
