// Linear Rec.709 coordinates throughout. A unit of scene light is paper white.
cbuffer Settings : register(b0) {
    float2 size; float mode; float page;
    float peak; float paper; float saturation; float time;
};
float4 vs(uint id : SV_VertexID) : SV_Position {
    return float4(id==2?3:-1,id==1?3:-1,0,1);
}
static const float3 Y=float3(.2126,.7152,.0722);
float hash(float2 p) {
    float3 q=frac(p.xyx*.1031);
    q+=dot(q,q.yzx+33.33);
    return frac((q.x+q.y)*q.z);
}
float noise(float2 p) {
    float2 f=frac(p),i=floor(p);
    f=f*f*(3-2*f);
    return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),
                lerp(hash(i+float2(0,1)),hash(i+1),f.x),f.y);
}
float3 sunDir() {return normalize(float3(.32+.12*sin(time*.42),.195,1));}
float3 sky(float3 ray) {
    float h=max(ray.y,0);
    float3 color=lerp(float3(1.25,.44,.17),float3(.10,.24,.53),smoothstep(0,.38,h));
    color*=1-.62*saturate(h);
    float r=distance(ray,sunDir());
    color+=float3(1,.69,.29)*(6*exp(-22*r)+.36*exp(-5*r));
    color+=float3(15,12,8)*(1-smoothstep(.041,.044,r));
    float x=atan2(ray.x,ray.z);
    [unroll] for(int i=0;i<3;i++) {
        float u=x*(6+3*i)+i*61;
        float ridge=(.14-.033*i)*(.13+.7*noise(float2(u,1))+
            .22*noise(float2(u*4,7))+.08*noise(float2(u*19,9)));
        color=lerp(color,float3(.22,.125,.155)*exp(-1.25*i),
            1-smoothstep(ridge-.001,ridge+.001,ray.y));
    }
    return color;
}
float3 center(int i) {
    float r=i==1?.60:.43;
    return float3((i-1)*1.15,r,i==1?.36:0);
}
float3 scene(float2 uv,float aspect) {
    float2 q=(uv-.5)*float2(aspect,-1);
    float3 eye=float3(0,1.06,-3.6);
    float3 ray=normalize(float3(q*max(1.02,1.9/aspect)+float2(0,-.105),1));
    float3 sun=sunDir();
    float hit=1e5;
    int material=-1;
    float ao=1;
    [unroll] for(int i=0;i<3;i++) {
        float3 to=center(i)-eye;
        float z=dot(to,ray);
        float d=z*z-dot(to,to)+to.y*to.y;
        if(d>0 && z-sqrt(abs(d))<hit){hit=z-sqrt(abs(d));material=i;}
    }
    if(material>=0){
        float3 n=normalize(eye+hit*ray-center(material));
        float3 refl=reflect(ray,n);
        float3 env=sky(refl);
        if(refl.y<0) {
            float3 reflectedSky=sky(float3(refl.x,-refl.y,refl.z));
            env=lerp(float3(.018,.036,.055),reflectedSky,.12+.43*pow(1+refl.y,7));
        }
        float fres=pow(saturate(1+dot(n,ray)),4);
        float3 paint=material==0?float3(.95,.028,.009):float3(.006,.44,.55);
        float key=saturate(dot(n,normalize(float3(-.6,.8,-.55))));
        float3 base=paint*(.045+.66*key+1.1*saturate(dot(n,sun)));
        float3 result=material==1?env*.87:base+env*(.08+.8*fres);
        result+=float3(5,3.7,2.9)*pow(saturate(dot(refl,normalize(float3(-.6,.8,-.55)))),105);
        return result*smoothstep(-1.12,-.69,n.y);
    }
    if(ray.y>-.002)return sky(ray);
    float3 p=eye-ray*eye.y/ray.y;
    float2 wave=p.xz*float2(3,32)+time*float2(.3,.55);
    float2 slope=float2(noise(wave),noise(wave+57))-.5;
    float3 refl=reflect(ray,normalize(float3(slope.x*.055,1,slope.y*.095)));
    float3 water=sky(refl)*(.24+.56*pow(saturate(1+ray.y),6))+float3(.006,.018,.032);
    [unroll] for(int j=0;j<3;j++){
        float2 off=p.xz-center(j).xz;
        ao*=1-.99*exp(-dot(off,off)*5);
        float3 to=center(j)-p;
        float t=dot(refl,to);
        float edge=length(to-max(t,0)*refl)-to.y;
        float3 tint=j==0?float3(.33,.012,.008):j==1?float3(.09,.1,.13):float3(.003,.16,.22);
        water=lerp(water,tint*(.22+abs(slope.y)),1-smoothstep(-.04,.04,edge));
    }
    return water*ao;
}
float shoulder(float x,float cap) {
    float knee=paper*.65;
    float span=max(.01,cap-knee);
    return min(x,knee)+span*(1-exp(-max(0,x-knee)/span));
}
float3 applyCurve(float3 rgb,float cap) {
    rgb=max(0,lerp(dot(rgb,Y).xxx,rgb,saturation))*paper;
    float v=max(.00001,max(rgb.r,max(rgb.g,rgb.b)));
    return rgb*shoulder(v,cap)/v;
}
float3 srgb(float3 v) {
    v=saturate(v);
    return lerp(12.92*v,1.055*pow(v,1/2.4)-.055,step(.0031308,v));
}
static const float shadow[10]={0,.01,.03,.1,.2,.5,1,2,4,8};
static const float light[10]={50,80,100,150,203,300,400,500,600,1000};
float lineMask(float y,float curve){return 1-smoothstep(.002,.005,abs(y-curve));}
float4 ps(float4 pos:SV_Position):SV_Target {
    float2 uv=pos.xy/size;
    bool split=mode==2 && page==0;
    bool low=mode==0 || (split && uv.x<.5);
    float cap=low?paper:peak;
    float3 rgb=0;
    if(page==0){
        float2 view=float2(split?frac(2*uv.x):uv.x,uv.y);
        rgb=applyCurve(scene(view,size.x/size.y*(split?.5:1)),cap);
        if(split && abs(pos.x-size.x*.5)<2)rgb=0;
    }else if(page==1){
        int i=min(9,int(uv.x*10));
        float v=uv.y<.48?shadow[i]:light[i];
        if(uv.y>.42 && uv.y<.58)v=0;
        if(uv.y>.93)v=100*pow(uv.x,2.2);
        rgb=v.xxx;
    }else if(page==2){
        int row=int(uv.y*6);
        float t=saturate(floor(uv.x*11)/10*saturation);
        float3 hue=row<2?float3(1,0,0):row<4?float3(0,1,0):float3(0,0,1);
        // P3-D65 primaries represented in linear sRGB, including negative components.
        if(row%2==1)hue=mul(float3x3(1.22494,-.22494,0,-.04206,1.04206,0,-.01964,-.07864,1.09828),hue);
        // Match luminance within each hue pair, keeping the brightest channel below white.
        float target=row<2?.17:row<4?.62:.06;
        rgb=paper*target*lerp(float3(1,1,1),hue/dot(hue,Y),t);
        if(frac(uv.y*3)>.96)rgb=0;
    }else if(page==4){
        // The host passes Windows SDR white in the clock slot on this static page.
        float level=uv.x<.625?time:paper;
        if(uv.x<.125 || uv.x>=.875 || uv.y<.25 || uv.y>=.75)level=0;
        if(mode==0)return float4(srgb(float3(level,level,level)/time),1);
        rgb=level.xxx;
    }else{
        float x=uv.x*paper*6;
        float s=shoulder(x,paper),h=shoulder(x,peak);
        float y=(.74-uv.y)/.7;
        float2 grid=abs(frac(float2(uv.x*6,y*4)+.5)-.5);
        rgb=(grid.x<.003 || grid.y<.004)?6:1.1;
        rgb=lerp(rgb,float3(98,46,13),lineMask(y,s/peak));
        rgb=lerp(rgb,float3(9,85,71),lineMask(y,h/peak));
        if(uv.y>.76)rgb=uv.y<.88?s:h;
    }
    if(mode==0)return float4(srgb(rgb/paper),1);
    return float4(rgb/80,1);
}
