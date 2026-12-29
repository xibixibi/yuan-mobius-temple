using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// The pool is at +12.865 m. The sluice and both parts of the culvert
// share one plane at -9.45 m. No second level, collision proxy or extra light.
public sealed class WaterMirror : System.IDisposable
{
    static readonly int Plane=Shader.PropertyToID("_YWaterPlane");
    static readonly int Image=Shader.PropertyToID("_YWaterMirror");
    readonly Camera source;
    readonly RenderPipeline.StandardRequest request = new();
    Camera camera;
    RenderTexture texture;
    float lastHeight;
    int updateFrame=-1, previous=-1;

    public Vector2Int Resolution=>texture&&updateFrame==Time.frameCount
        ?new Vector2Int(texture.width,texture.height):Vector2Int.zero;
    public WaterMirror(Camera view) { source=view; }

    void CheckTarget(int w,int h)
    {
        if(texture && texture.width==w && texture.height==h)return;
        ReleaseTexture();
        texture=new RenderTexture(w,h,24,RenderTextureFormat.ARGBHalf,RenderTextureReadWrite.Linear) {
            name="水上倒景",wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Bilinear,
            useMipMap=false,autoGenerateMips=false,hideFlags=HideFlags.HideAndDontSave
        };
        if(!texture.Create())throw new System.Exception("水面镜像纹理不可用");
        request.destination=texture;
    }
    void ReleaseTexture()
    {
        if(!texture)return;
        texture.Release();Object.Destroy(texture);texture=null;
    }
    public void Tick(int room,int level)
    {
        var eye=source.transform;
        // Keep the same reflected view from both sides of an open door.
        bool upper=room==1||(room==0&&eye.position.z<-12.4f&&eye.forward.z<.42f)
            ||(room==2&&eye.position.z>-31.1f&&eye.forward.z>-.42f);
        bool lower=room==12||room==13||(room==14&&eye.position.z>-51.5f&&eye.forward.z>-.42f);
        float sea=upper?12.865f:-9.45f;
        Shader.SetGlobalVector(Plane,Vector4.zero);
        if(level<2 || (!upper&&!lower) || eye.position.y<sea+.15f)
        {
            previous=-1;
            return;
        }
        if (!camera)
        {
            var go=new GameObject("水面反射摄影机"){hideFlags=HideFlags.HideAndDontSave};
            camera=go.AddComponent<Camera>();
            camera.enabled=false;
            camera.CopyFrom(source);
            camera.enabled=false;
            camera.allowMSAA=false;camera.allowHDR=true;
            camera.cullingMask=source.cullingMask & ~(1<<HolyAir.Layer) & ~(1<<5);
            camera.useOcclusionCulling=false;
            var data=camera.GetUniversalAdditionalCameraData();
            data.SetRenderer(1);
            data.renderPostProcessing=false;data.renderShadows=false;
            data.requiresDepthTexture=false;data.requiresColorTexture=false;
            data.antialiasing=AntialiasingMode.None;
        }
        int stride=level==3?2:3;
        int w=Mathf.Clamp(source.pixelWidth/stride,128,1440);
        int h=Mathf.Max(64,Mathf.RoundToInt(w/source.aspect));
        CheckTarget(w,h);
        if(updateFrame!=Time.frameCount || previous!=room || lastHeight!=sea)
        {
            previous=room;lastHeight=sea; updateFrame=Time.frameCount;
            Matrix4x4 flip=Matrix4x4.identity;
            flip.m11=-1;flip.m13=2f*sea;
            Matrix4x4 m=source.worldToCameraMatrix*flip;
            camera.transform.position=flip.MultiplyPoint3x4(eye.position);
            camera.transform.rotation=Quaternion.LookRotation(flip.MultiplyVector(eye.forward),-flip.MultiplyVector(eye.up));
            camera.worldToCameraMatrix=m;
            camera.aspect=source.aspect;
            camera.fieldOfView=source.fieldOfView;
            // Clip the model a centimetre above the water so it never
            // reflects itself or the supporting stone below the surface.
            Vector3 a=m.MultiplyPoint3x4(Vector3.up*(sea+.014f));
            Vector3 n=m.MultiplyVector(Vector3.up).normalized;
            camera.projectionMatrix=source.CalculateObliqueMatrix(new Vector4(n.x,n.y,n.z,-Vector3.Dot(n,a)));
            bool old=GL.invertCulling;
            try
            {
                GL.invertCulling=!old;
                RenderPipeline.SubmitRenderRequest(camera,request);
            }
            finally { GL.invertCulling=old; }
        }
        Shader.SetGlobalTexture(Image,texture);
        Shader.SetGlobalVector(Plane,new Vector4(1,sea,1f/w,1f/h));
    }
    public void Dispose()
    {
        Shader.SetGlobalVector(Plane,Vector4.zero);
        Shader.SetGlobalTexture(Image,Texture2D.blackTexture);
        ReleaseTexture();
        if(camera) Object.Destroy(camera.gameObject);
    }
}
