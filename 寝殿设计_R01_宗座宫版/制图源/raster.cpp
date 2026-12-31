// Orthographic z buffer, two-sided preview relief, depth/part outlines.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
extern "C" __declspec(dllexport) void paint(int w,int h,int count,float* v, unsigned char* key,unsigned char* pix, unsigned char* ids,float depth){
 vector<float> z(w*h,-1e9f);
 for(int i=0;i<count;i++,v+=9,key+=4){
 float x=v[0],y=v[1],l=v[2],a=v[3]-x,b=v[4]-y,c=v[5]-l,d=v[6]-x,e=v[7]-y,f=v[8]-l;
 float det=a*e-b*d;
 if(abs(det)<1e-7)continue;
 float nx=(b*f-c*e)/det,ny=(c*d-a*f)/det;
 float light=(-.39f*nx-.64f*ny+.69f)/sqrtf(nx*nx+ny*ny+1);
 float lum=.69f+.43f*max(-.56f,light);
 bool walnut=(key[0]==117&&key[1]==73)||(key[0]==73&&key[1]==44)||(key[0]==172&&key[1]==116)||(key[0]==214&&key[1]==177);
 bool chased=(key[0]==191&&key[1]==198)||(key[0]==133&&key[1]==103)||(key[0]==172&&key[1]==128)||(key[0]==178&&key[1]==145);
 float spec = chased ? (53*pow(max(0.f,light),14)+ 18*pow(max(0.f,1-light)*.68f,5)) : 0;
 bool vertical=max(abs(b),abs(e))>max(abs(a),abs(d))*1.16f;
 int xmin=max(0,(int)floor(min(x,min(v[3],v[6])))),xmax=min(w-1,(int)ceil(max(x,max(v[3],v[6]))));
 int ymin=max(0,(int)floor(min(y,min(v[4],v[7])))),ymax=min(h-1,(int)ceil(max(y,max(v[4],v[7]))));
 for(int j=ymin;j<=ymax;j++)for(int k=xmin;k<=xmax;k++){
 float dx=k+.5f-x,dy=j+.5f-y;
 float u=(dx*e-dy*d)/det,t=(dy*a-dx*b)/det;
 if(u<-.000001f || t<-.000001f || u+t>1.000001f)continue;
 float zz=l+c*u+f*t;int idx=j*w+k;if(zz<z[idx])continue;
 z[idx]=zz;ids[idx]=key[3];
 float shade=lum;
 if(walnut){
   float X=vertical?j:k,Y=vertical?k:j;
   float f=Y+.018f*X+1.55f*sinf(.017f*X+.02f*Y)+.9f*sinf(.04f*X+.03f*Y);
   shade+=.022f*sinf(.27f*f)+.026f*sinf(.0644f*f)+.022f*sinf(1.256f*f);
 }
 for(int q=0;q<3;q++)pix[idx*3+q]=(unsigned char)min(255.f,key[q]*shade+spec+3.5f);
 }}
 for(int j=1;j<h-1;j++)for(int k=1;k<w-1;k++){
 int a=j*w+k;if(!ids[a])continue;
 // A fine short occlusion edge helps read overlapping material layers in the plates.
 float occlusion=1;
 if(j>=8 && j<h-8 && k>=8 && k<w-8) {
  for(int s:{-6,6,-6*w,6*w,4*w+4,-4*w-4,4*w-4,-4*w+4})
   if(z[a+s]-z[a]>max(10.f,depth*.023f))occlusion-=.033f;
  for(int q=0;q<3;q++)pix[a*3+q]=(unsigned char)(pix[a*3+q]*occlusion);
 }
 for(int s:{-1,1,w,-w}){
  if(ids[a]!=ids[a+s]||z[a+s]-z[a]>max(5.f,depth*.015f)){
   for(int q=0;q<3;q++)pix[a*3+q]=(unsigned char)(pix[a*3+q]*.48f+11.f);break;
  }
 }}
}
