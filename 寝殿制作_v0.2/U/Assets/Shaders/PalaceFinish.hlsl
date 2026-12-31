#ifndef Y_PALACE_FINISH_INCLUDED
#define Y_PALACE_FINISH_INCLUDED

// A single filtered RGBA sample per finished surface. Map and repeat
// are per material; atlas paintings never supply the tangent normals.
TEXTURE2D(_Micro);

struct YFinish {
    float occlusion;
    float metal;
    float nap;
};

// The aisle runs from the south doors to the bed. The two oblique tracks
// begin at the outer stone walk and continue to the paired service doors.
float YPileTraffic(float2 floorPos,float variation) {
    float shift=(variation-.5)*.31;
    float lane=1-smoothstep(.13,.75,abs(floorPos.x+shift));
    float diagonal=abs(abs(floorPos.x)+floorPos.y+shift)*.7071;
    float access=(1-smoothstep(.07,.58,diagonal))*smoothstep(2.21,3.29,-floorPos.y);
    return max(lane,access);
}

// Contact is tied to the actual table heights in Supports, the door
// pulls and the fronts of the two low cabinets. Keep wall trim untouched.
float YBurnish(float3 localPos,float up,float mottling) {
    float top=0;
    if(_Imprint.x>0) {
        float lip=max(abs(localPos.x),abs(localPos.z)*(_Imprint.x>1.5?1.84:1.0))/_Imprint.x;
        float table=(1-smoothstep(.012,.069,abs(localPos.y-_Imprint.y)))*smoothstep(.08,.66,up);
        top=table*smoothstep(.18,.42,lip);
    }
    float handle=0;
    if(_Touch.w>0) {
        if(_Touch.z>0)localPos.z=abs(localPos.z);
        float3 r=(localPos-_Touch.xyz)/_Touch.w;
        handle=1-smoothstep(.11,1.,dot(r,r));
    }
    return saturate(max(top,handle)*(.67+.62*mottling));
}

YFinish YFineFinish(float3 p,float3 localPos,float3 roomPos,float3 N,float3 view,float2 uv,
                    float4 relief,float4 grain,float marble,
                    inout float3 normal,inout float3 color,inout float patina) {
    YFinish f;
    f.occlusion=1;
    f.metal=_Finish.x;
    f.nap=0;
    float cut=_Craft.x;
    if(cut==0)return f;

    // The metal UVs have poles and many independent small cast parts;
    // use a continuous oblique tool projection in the object's own frame.
    float2 st=uv;
    if(cut==3)st=localPos.xy+localPos.zz*float2(.59,.33);
    if(cut==4)st=roomPos.xz;
    st*=_Craft.yz;
    float2 dx=ddx(st),dy=ddy(st);
    float3 px=ddx(p),py=ddy(p);
    float3 a=cross(py,N),b=cross(N,px);
    float3 u=a*dx.x+b*dy.x,v=a*dx.y+b*dy.y;
    float uu=dot(u,u),vv=dot(v,v);
    // Trilinear mip selection plus a soft bound on the longest projected
    // footprint. Attenuate height before it becomes a subpixel specular.
    float span2=max(dot(dx,dx),dot(dy,dy))*(512*512);
    float visible=1-smoothstep(4.,166.,span2);
    float4 micro=0;
    UNITY_BRANCH if(visible>0)
        micro=(SAMPLE_TEXTURE2D_GRAD(_Micro,sampler_Relief,st,dx,dy)-.5)*visible;
    float strength=0;

    if(cut==1 || cut==9){
        // woodcut.py projects .19 of the stock thickness onto longitudinal
        // U. A collapsible U gradient identifies a cut across the fibres.
        float end=0;
        if(cut==1){
            float3 area=cross(px,py);
            float grad2=uu/max(1e-24,dot(area,area)*_Craft.y*_Craft.y);
            end=1-smoothstep(.033,.147,grad2);
        }
        float pore=lerp(micro.b,micro.a*1.65,end);
        float touch=YBurnish(localPos,N.y,grain.r);
        float closed=smoothstep(.11,.38,-pore);
        float veneer=cut==9?.47:1;
        color*=1+veneer*(.94*pore-.064*end+.038*touch);
        f.occlusion-=.123*closed*veneer;
        patina+=veneer*(.39*pore-.079*closed-.074*end+.139*touch);
        strength=veneer*(.74-.32*touch-.25*end);
    }
    if(cut==2){
        float honed=smoothstep(.25,.48,_Finish.y);
        float voids=smoothstep(.097,.326,-micro.b);
        float crystal=smoothstep(.075,.22,micro.b);
        // Authored carving relief is left in place. On cut stone alpha
        // carries the existing polish map, including porous recesses.
        float cavity=saturate((.49-relief.b)*3.31);
        float variation=.83*micro.b+.079*(grain.g-.5);
        color*=1+variation*float3(.92,.983,1.076)+.048*crystal;
        f.occlusion-=.17*voids+.084*cavity;
        patina+=.57*micro.a+.048*crystal-.081*cavity+.026*N.y;
        strength=lerp(.94,.44,honed);
    }
    if(cut==3){
        float rubbed=YBurnish(localPos,N.y,grain.g);
        float iron=(_Kind==15 || _Kind==0)?1:0;
        float oxide=saturate((.51-grain.r)*1.42-.48*micro.a)*(1-rubbed);
        float scale=lerp(.084,.24,iron)*oxide;
        color*=(1+.79*micro.b+.055*rubbed)*(1-scale);
        f.metal=saturate(f.metal+.052*rubbed-scale);
        f.occlusion-=.10*smoothstep(.12,.32,-micro.a);
        patina+=.62*micro.a+.107*rubbed-.082*oxide;
        strength=(.43+.35*iron)*(1-.52*rubbed);
    }
    if(cut==4){
        float worn=YPileTraffic(roomPos.xz,grain.g)*(1-marble);
        float wool=(1-marble)*(1-.44*worn);
        float nap=dot(view,float3(0,0,1));
        color*=1+.82*micro.b*wool+.035*nap*wool+.046*worn;
        patina+=.29*micro.a*wool+.068*worn;
        f.occlusion-=.08*wool*smoothstep(.12,.36,-micro.b);
        f.nap=.27*wool;
        strength=.79*wool;
    }
    if(cut>=5 && cut<=8){
        // Develop the warp from the actual cloth coordinates. Different
        // parts can turn round an edge without their sheen jumping axes.
        float across=dot(view,u)*rsqrt(max(1e-21,uu));
        float along=dot(view,v)*rsqrt(max(1e-21,vv));
        float fibre=saturate(1-across*across);
        float silk=cut==5?1:0;
        float flax=cut==6?1:0;
        // Gilt yarn is confined to warm highlights of the embroidered
        // atlases. Plain silk, unbleached flax and red dye are excluded.
        float stitch=smoothstep(.145,.39,color.g)*smoothstep(.065,.24,color.r-color.b)
                    *smoothstep(.018,.123,color.g-color.b)*_Craft.w;
        float velour=(1-silk-flax)*(1-stitch);
        float lay=along*(.077+.066*(grain.r-.5));
        color*=1+micro.b*(.74+.12*flax)+velour*lay;
        patina+=.26*micro.a+.17*silk+.057*fibre*(silk+stitch)-.051*flax
                +.307*stitch+.045*velour*(grain.r-.5);
        f.metal=.138*stitch;
        f.occlusion-=.073*smoothstep(.113,.385,-micro.b);
        f.nap=(.154*flax+.59*silk+.86*velour+.43*stitch)*(.71+.51*fibre+.19*along);
        strength=.54+.256*flax-.19*silk;
    }
    float3 bump=(u*micro.x+v*micro.y)*rsqrt(max(1e-21,max(uu,vv)));
    normal=normalize(normal+2*strength*bump);
    return f;
}

float YFinishSmoothness(float smoothness,float3 n){
    // A rapidly curving metal lip must not resolve a narrower lobe than
    // its variation across a pixel. Leave broad or matte surfaces alone.
    float3 x=ddx(n),y=ddy(n);
    float variance=min(.041,.119*(dot(x,x)+dot(y,y)));
    return min(smoothness,1-sqrt(sqrt(variance)));
}

#endif
