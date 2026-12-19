using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// 第二章末的记忆。临时近景舞台不依赖关卡的变换、灯光或物件状态。
// 时间完全由宿主控制，暂停、跳过和提前释放不依赖协程或 MonoBehaviour 回调。
public sealed partial class PrologueStill : IDisposable
{
    const int Layer = 27;
    const float Tau = 2*Mathf.PI;
    const float Duration = 8.5f;
    static readonly Vector3 Stage = new Vector3(256,128,-384);
    static readonly Vector3 U = Vector3.up, X = Vector3.right, Z = Vector3.forward;
    static Vector3 V(float x,float y,float z) => new Vector3(x,y,z);
    static Color Tint(int rgb) => new Color((rgb>>16 & 255)/255f,(rgb>>8 & 255)/255f,(rgb&255)/255f);

    readonly Camera view;
    readonly GameObject root;
    readonly List<Object> resources = new List<Object>();
    readonly List<Light> hiddenLights = new List<Light>();
    readonly Vector3 priorPosition;
    readonly Quaternion priorRotation;
    readonly Color priorBackground;
    readonly CameraClearFlags priorClear;
    readonly int priorMask;
    readonly float priorFoV, priorNear, priorFar;
    readonly float priorBack;
    readonly bool priorFog, priorCulling;
    readonly AmbientMode priorAmbient;
    readonly SphericalHarmonicsL2 priorProbe;
    System.Random rng;
    bool disposed;
    float RandomFloat(float min,float max) => min + (max-min)*(float)rng.NextDouble();
    T Keep<T>(T obj) where T:Object { resources.Add(obj); return obj; }

    public PrologueStill(Camera camera)
    {
        if (!camera) throw new ArgumentNullException(nameof(camera));
        view = camera;
        priorPosition = camera.transform.localPosition;
        priorRotation = camera.transform.localRotation;
        priorBackground = camera.backgroundColor;
        priorClear = camera.clearFlags;
        priorMask = camera.cullingMask;
        priorFoV = camera.fieldOfView;
        priorNear = camera.nearClipPlane;
        priorFar = camera.farClipPlane;
        priorFog = RenderSettings.fog;
        priorBack = Shader.GetGlobalFloat("_YuanBack");
        priorAmbient = RenderSettings.ambientMode;
        priorProbe = RenderSettings.ambientProbe;
        priorCulling = camera.useOcclusionCulling;
        root = new GameObject("回忆 · 奉献盘") { layer = Layer };
        root.transform.position = Stage;
        try
        {
            foreach (var light in view.GetComponentsInChildren<Light>(true))
                if (light.enabled) { hiddenLights.Add(light); light.enabled = false; }
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Tint(0x080a13);
            camera.cullingMask = (1<<Layer) | (priorMask & (1<<5));
            camera.useOcclusionCulling = false;
            camera.nearClipPlane = .03f;
            camera.farClipPlane = 28f;
            RenderSettings.fog = false;
            Shader.SetGlobalFloat("_YuanBack",0);
            var lightProbe = new SphericalHarmonicsL2();
            lightProbe.AddAmbientLight(new Color(.042f,.033f,.052f));
            lightProbe.AddDirectionalLight(new Vector3(.5f,.7f,.4f).normalized,new Color(.084f,.106f,.165f),.85f);
            RenderSettings.ambientMode = AmbientMode.Custom;
            RenderSettings.ambientProbe = lightProbe;
            PrepareMaterials();
            MakeTray();
            MakeShoe(-1);
            MakeShoe(1);
            SetLights();
            SetLens();
            Step(0,false);
        }
        catch { Dispose(); throw; }
    }

    public void Step(float elapsed, bool gentleMotion)
    {
        if (disposed || !view || !root) return;
        float t = Mathf.Clamp(elapsed,0,Duration);
        float k = Mathf.SmoothStep(0,1,Mathf.Clamp01((t-.25f)/6.94f));
        float track = gentleMotion ? .51f + k*.084f : k;
        Vector3 aim = V(.014f+.025f*track, .025f+.128f*track, -.083f+track*.043f);
        Vector3 local = V(1.23f-.31f*track, 3.48f-.552f*track, -5.85f+.894f*track);
        view.transform.SetPositionAndRotation(Stage+local, Quaternion.LookRotation(aim-local, U));
        float ratio = Mathf.Clamp(view.aspect, .68f, 3.6f);
        view.fieldOfView = 2*Mathf.Atan(Mathf.Tan(14.1f*Mathf.Deg2Rad) * Mathf.Max(1,1.62f/ratio))*Mathf.Rad2Deg;
        MoveLight(t,gentleMotion);
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        RestoreLens();
        if (root) { root.SetActive(false); Object.Destroy(root); }
        foreach (var item in resources) if (item) Object.Destroy(item);
        resources.Clear();
        if (view)
        {
            view.transform.localPosition = priorPosition;
            view.transform.localRotation = priorRotation;
            view.backgroundColor = priorBackground;
            view.clearFlags = priorClear;
            view.cullingMask = priorMask;
            view.fieldOfView = priorFoV;
            view.nearClipPlane = priorNear;
            view.farClipPlane = priorFar;
            view.useOcclusionCulling = priorCulling;
        }
        foreach (var light in hiddenLights) if (light) light.enabled = true;
        hiddenLights.Clear();
        Shader.SetGlobalFloat("_YuanBack",priorBack);
        RenderSettings.fog = priorFog;
        RenderSettings.ambientProbe = priorProbe;
        RenderSettings.ambientMode = priorAmbient;
    }

    Transform Child(string name)
    {
        var o = new GameObject(name) { layer = Layer };
        o.transform.SetParent(root.transform,false);
        return o.transform;
    }
}
