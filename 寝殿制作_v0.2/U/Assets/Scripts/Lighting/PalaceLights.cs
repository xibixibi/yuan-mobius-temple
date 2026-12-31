using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering.Universal;

// The placement file is the source of truth for the emitting surfaces in both
// the editor bake and the player. Each point is relative to the actual wick.
public sealed class PalaceLights : IDisposable
{
    [Serializable] sealed class Layout { public Piece[] items; }
    [Serializable] sealed class Piece { public string key,label; public float[] p; }

    public static Vector3 Ray(bool night) =>
        (night ? new Vector3(-.165f,-1,.12f) : new Vector3(.245f,-1,-.105f)).normalized;

    enum Family { Sky, Hearth, Vigil, Candle }
    sealed class Source
    {
        internal Light lamp;
        internal Family family;
        internal Vector3 origin;
        internal Color colour;
        internal float intensity, range, phase;
        internal int shadowTier;
    }
    readonly Transform root;
    readonly Source[] sources;
    public static Light[] Create(Transform parent,bool night,bool back,int quality=3)
    {
        var group=MakeSources(parent);
        Configure(group,night,back,quality,13);
        return Array.ConvertAll(group,s=>s.lamp);
    }

    public PalaceLights(Transform parent)
    {
        root=new GameObject("R01 · 天光与火光").transform;
        root.SetParent(parent,false);
        root.gameObject.SetActive(false);
        sources=MakeSources(root);
    }

    static Source[] MakeSources(Transform parent)
    {
        var result=new List<Source>();
        void Add(Family kind,Vector3 centre,Color colour,float power,float range,int tier,string label="")
        {
            var go=new GameObject("R01_灯_"+kind+label);
            go.transform.SetParent(parent,false);
            var l=go.AddComponent<Light>();
            l.type=kind==Family.Sky?LightType.Directional:LightType.Point;
            l.GetUniversalAdditionalLightData().usePipelineSettings=false;
            l.renderMode=LightRenderMode.Auto;
            result.Add(new Source{
                lamp=l,origin=centre,family=kind,colour=colour,intensity=power,range=range,
                phase=Vector3.Dot(centre,new Vector3(11.9f,7.6f,18.5f)),shadowTier=tier
            });
        }
        Add(Family.Sky,new Vector3(0,25,-8.5f),Color.white,1,32,2);
        var scene=JsonUtility.FromJson<Layout>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"Palace","layout.json")));
        foreach(var p in scene.items)
        {
            var origin=new Vector3(p.p[0],p.p[1],p.p[2]);
            if(p.key=="Embers")
            {
                // Offset from the fuel bed to the luminous centre of the plume.
                Add(Family.Hearth,origin+new Vector3(-.265f,.532f,0),new Color(1,.639f,.348f),1.9f,6.1f,2);
                continue;
            }
            if(p.key=="LivingWick")
            {
                Add(Family.Vigil,origin+Vector3.up*.066f,new Color(1,.808f,.525f),.242f,3.35f,1);
                continue;
            }
            if(p.key!="Wick" && p.key!="OilWick")continue;
            var suffix="_"+p.label;
            if(p.label.StartsWith("Vigil",StringComparison.Ordinal))
                Add(Family.Candle,origin+Vector3.up*.035f,new Color(1,.729f,.43f),.015f,.69f,-1,suffix);
            else if(p.label.StartsWith("RuleCandle",StringComparison.Ordinal))
                Add(Family.Candle,origin+Vector3.up*.051f,new Color(1,.742f,.462f),.056f,1.82f,-1,suffix);
            else if(p.key=="OilWick")
                Add(Family.Candle,origin+Vector3.up*.039f,new Color(1,.79f,.517f),.194f,3.45f,-1,suffix);
            else if(p.label.StartsWith("GlassWick",StringComparison.Ordinal))
                Add(Family.Candle,origin+Vector3.up*.05f,new Color(1,.76f,.48f),.241f,3.14f,-1,suffix);
            else
                Add(Family.Candle,origin+Vector3.up*.08f,new Color(1,.749f,.47f),.51f,4.42f,1,suffix);
        }
        return result.ToArray();
    }

    static void Configure(Source[] entries,bool night,bool back,int quality,int mode)
    {
        foreach(var s in entries)
        {
            var l=s.lamp;
            bool sun=s.family==Family.Sky;
            var point=s.origin;
            if(back && !sun)point.x=-point.x;
            l.transform.SetPositionAndRotation(point,sun?Quaternion.LookRotation(Ray(night)):Quaternion.identity);
            l.color=sun ? (night ? new Color(.703f,.802f,1f) : new Color(1f,.935f,.81f)) :
                back ? (s.family==Family.Hearth?new Color(.55f,.747f,1):new Color(.722f,.842f,1)) : s.colour;
            if(sun)s.intensity=night?.266f:2.48f;
            l.intensity=s.intensity;
            l.range=s.range;
            l.bounceIntensity=1;
            l.enabled=mode>=10 || mode==4 || mode==(s.family switch{
                Family.Sky=>3, Family.Hearth=>6, Family.Candle=>7, _=>8
            });
            bool casts=s.shadowTier>=0 && (sun || quality>=2 || s.family==Family.Hearth);
            l.shadows=casts?LightShadows.Soft:LightShadows.None;
            l.shadowNearPlane=sun?.15f:.025f;
            l.shadowBias=sun?.25f:.29f;
            l.shadowNormalBias=sun?.27f:.24f;
            l.shadowStrength=1;
            var options=l.GetUniversalAdditionalLightData();
            if(Application.isPlaying)options.additionalLightsShadowResolutionTier=Mathf.Clamp(s.shadowTier+quality-3,0,2);
            options.softShadowQuality=quality>=3?SoftShadowQuality.High:SoftShadowQuality.Medium;
        }
    }

    public void Sync(bool active,bool night,bool back,int quality,int mode)
    {
        if(active)
        {
            Configure(sources,night,back,quality,mode);
            RenderSettings.sun=sources[0].lamp.enabled?sources[0].lamp:null;
            Shader.SetGlobalColor("_R01SkyWindow",night ? new Color(.12f,.19f,.37f) : new Color(1.25f,1.36f,1.55f));
        }
        else if(RenderSettings.sun==sources[0].lamp) RenderSettings.sun=null;
        root.gameObject.SetActive(active);
    }

    public void Tick(float t)
    {
        foreach(var s in sources)
        {
            if(!s.lamp.enabled || s.family==Family.Sky)continue;
            // Match Hearth.shader's three pulsation channels. Keep the origin
            // stationary so a passing tongue never jitters the grate's shadow.
            float variation=s.family==Family.Hearth
                ? .068f*Mathf.Sin(t*5.71f)+.047f*Mathf.Sin(t*11.83f+.85f)+.021f*Mathf.Sin(t*21.17f+1.65f)
                : s.family==Family.Vigil
                ? .031f*Mathf.Sin(7.3f*t)+.019f*Mathf.Cos(13.45f*t+.5f*Mathf.Sin(3.3f*t))
                : .024f*Mathf.Sin(8.7f*t+s.phase)+.011f*Mathf.Sin(16.7f*t-.41f*s.phase);
            s.lamp.intensity=s.intensity*(1+variation);
        }
    }

    public void Dispose()
    {
        if(root)UnityEngine.Object.Destroy(root.gameObject);
    }
}

