using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public sealed partial class PrologueStill
{
    UniversalAdditionalCameraData cameraData;
    bool post;
    AntialiasingMode antialiasing;
    LayerMask volumeMask;

    void SetLens()
    {
        cameraData=view.GetComponent<UniversalAdditionalCameraData>();
        if (!cameraData) return;
        post=cameraData.renderPostProcessing;
        antialiasing=cameraData.antialiasing;
        volumeMask=cameraData.volumeLayerMask;
        var volume=Child("回忆 · 柔光").gameObject.AddComponent<Volume>();
        volume.isGlobal=true;
        volume.priority=100;
        var profile=Keep(ScriptableObject.CreateInstance<VolumeProfile>());
        volume.sharedProfile=profile;
        var bloom=Keep(profile.Add<Bloom>());
        bloom.intensity.Override(.28f);
        bloom.threshold.Override(.96f);
        bloom.scatter.Override(.67f);
        var color=Keep(profile.Add<ColorAdjustments>());
        color.saturation.Override(-1);
        color.contrast.Override(19);
        color.postExposure.Override(-.08f);
        cameraData.antialiasing=AntialiasingMode.FastApproximateAntialiasing;
        cameraData.volumeLayerMask=1<<Layer;
        cameraData.renderPostProcessing=true;
    }

    void RestoreLens()
    {
        if (!cameraData) return;
        cameraData.renderPostProcessing=post;
        cameraData.antialiasing=antialiasing;
        cameraData.volumeLayerMask=volumeMask;
    }
}
