using System;
using System.IO;
using UnityEngine;
using UnityEngine.UI;

// R01 only. This is a translation of the two published clauses. The physical
// inlay can be cut separately, but must refer to the same ordered clause IDs.
public partial class LoopWalker
{
    [Serializable] class RubricText { public string id,title; public string[] lines; }
    Transform readingDesk;
    GameObject translation, readHint;
    RectTransform readingRoot;
    bool reading, withinRead;

    bool Readable(bool locked)
    {
        if(!locked || !PalaceAssembly.Active || room!=0 || fly || tripod || expanded || fade>.01f)return false;
        if(!readingDesk) {
            var deskObject=GameObject.Find("PC_Rubric");
            if(!deskObject)return false;
            readingDesk=deskObject.transform;
        }
        var origin=readingDesk.InverseTransformPoint(cam.position);
        var dir=readingDesk.InverseTransformDirection(cam.forward);
        // Test the actual inclined face, not a room-sized trigger or the back.
        var tilt=Quaternion.Euler(-9,0,0);
        Vector3 a=tilt*(origin-new Vector3(0,1.289f,.001f)), b=tilt*dir;
        float limit=withinRead?1.88f:1.80f;
        if(a.z>-.08f || b.z<.36f || a.sqrMagnitude>limit*limit)return false;
        var hit=a+b*((-.044f-a.z)/b.z);
        float leeway=withinRead?.044f:.012f;
        if(Mathf.Abs(hit.x)>.384f+leeway || Mathf.Abs(hit.y)>.52f+leeway)return false;
        if(Physics.Raycast(cam.position,cam.forward,out var block,(-.044f-a.z)/b.z,
                           Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)
           && !block.transform.IsChildOf(readingDesk.parent))return false;
        return true;
    }

    bool HandleRubric(bool space,bool escape,bool locked)
    {
        withinRead=Readable(locked);
        bool was=reading;
        reading=withinRead && !escape && (space?!reading:reading);
        if(withinRead && !readingRoot)MakeReader();
        if(readingRoot){
            bool hint=withinRead && !reading;
            if(readHint.activeSelf!=hint)readHint.SetActive(hint);
            if(translation.activeSelf!=reading)translation.SetActive(reading);
            if(withinRead)readingRoot.localScale=Vector3.one*Mathf.Min(view.pixelWidth/1280f,view.pixelHeight/900f);
        }
        if(was || reading){hold=0;tip="";return true;}
        return false;
    }

    void MakeReader()
    {
        var page=JsonUtility.FromJson<RubricText>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath,"Palace","R01Rubric.json")));
        if(page.id!="R01" || page.lines.Length!=2)throw new InvalidDataException("R01 rubric");
        var canvas=new GameObject("R01 · 译读",typeof(Canvas)).GetComponent<Canvas>();
        canvas.transform.SetParent(transform,false);
        canvas.renderMode=RenderMode.ScreenSpaceCamera;
        canvas.worldCamera=view;canvas.planeDistance=view.nearClipPlane+.018f;
        canvas.sortingOrder=91;
        Font font=Font.CreateDynamicFontFromOSFont(new[]{"SimSun","Microsoft YaHei","Arial"},52);
        RectTransform Panel(Transform parent,string label,float x,float y,float w,float h) {
            var r=new GameObject(label,typeof(RectTransform)).GetComponent<RectTransform>();
            r.SetParent(parent,false);r.sizeDelta=new Vector2(w,h);r.anchoredPosition=new Vector2(x,y);return r;
        }
        Color Tint(string hex){ColorUtility.TryParseHtmlString("#"+hex,out var c);return c;}
        RectTransform Fill(Transform parent,float x,float y,float w,float h,string color,float angle=0) {
            var r=Panel(parent,"饰线",x,y,w,h);r.localEulerAngles=new Vector3(0,0,angle);
            var im=r.gameObject.AddComponent<Image>();im.color=Tint(color);im.raycastTarget=false;return r;
        }
        void Copy(Transform parent,string label,int pt,float x,float y,string color) {
            var r=Panel(parent,"文",x,y,720,pt*1.72f);
            var t=r.gameObject.AddComponent<Text>();t.font=font;t.fontSize=pt;
            t.alignment=TextAnchor.MiddleCenter;t.supportRichText=false;t.raycastTarget=false;
            t.color=Tint(color);t.text=label;
        }
        readingRoot=Panel(canvas.transform,"仪轨",0,0,1280,900);
        var tag=Fill(readingRoot,0,-305,292,58,"101623F6");
        readHint=tag.gameObject;
        const string gilt="D2AE71",ivory="F5E6C8",edge="95744A";
        foreach(int s in new[]{-1,1}){
            Fill(tag,0,s*27,288,1,edge);Fill(tag,s*127,0,7,7,gilt,45);
        }
        Copy(tag,"空格　 阅读仪轨",24,0,0,ivory);
        var p=Fill(readingRoot,0,0,674,558,"0D1521FC");translation=p.gameObject;
        Fill(p,0,0,652,536,edge);Fill(p,0,0,648,532,"162437");
        Fill(p,0,0,634,518,"101A2B");
        foreach(int s in new[]{-1,1}) {
            foreach(int t in new[]{-1,1}){
                Fill(p,302*s,t*244,14,14,gilt,45);
                Fill(p,302*s,t*244,9,9,"162437",45);
                Fill(p,276*s,t*244,31,1,gilt);
                Fill(p,302*s,t*218,1,31,gilt);
            }
            Fill(p,117*s,95,202,1,edge);Fill(p,117*s,-138,202,1,edge);
        }
        foreach(int y in new[]{95,-138})Fill(p,0,y,10,10,gilt,45);
        Copy(p,"铭 文 译 读",21,0,204,gilt);
        Copy(p,page.title,46,0,147,ivory);
        for(int j=0;j<page.lines.Length;j++)Copy(p,page.lines[j],40,0,16-77*j,ivory);
        Copy(p,"空格  /  Esc　 收起",22,0,-193,gilt);
    }
}
