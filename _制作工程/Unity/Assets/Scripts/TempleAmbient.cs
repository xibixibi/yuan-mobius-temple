using UnityEngine;
using UnityEngine.Rendering;

// 白模用的天光：上冷下暖的环境光，不用烘焙，编辑器里和打包后一样亮
[ExecuteAlways]
public class TempleAmbient : MonoBehaviour
{
    public Color sky = new Color(.40f, .43f, .48f), ground = new Color(.25f, .235f, .215f), front = new Color(.07f, .065f, .06f);
    void OnEnable() { Apply(); }
    void OnValidate() { Apply(); }
    public void Apply()
    {
        var sh = new SphericalHarmonicsL2(); sh.AddAmbientLight((sky + ground) * .5f); sh.AddDirectionalLight(Vector3.up, sky - ground, .5f); sh.AddDirectionalLight(new Vector3(.8f, 0, .6f), front, 1); sh.AddDirectionalLight(new Vector3(-.6f, 0, -.8f), front, .45f);   // 四面墙给一点明暗差，转角看得清
        RenderSettings.ambientMode = AmbientMode.Custom; RenderSettings.ambientProbe = sh; RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
    }
}
