using System;
using UnityEngine;
using UnityEngine.UI;

// 备用字库每个文字区域只占一个 Graphic，图集共用。常规路径仍用系统的动态字体。
public sealed class TempleGlyphRun : MaskableGraphic
{
    Texture face;
    Func<VertexHelper, bool> build;
    int lastKey;
    public override Texture mainTexture => face ? face : Texture2D.whiteTexture;

    public void Set(Texture atlas, int key, Func<VertexHelper,bool> callback)
    {
        bool different = face != atlas;
        bool update = different || build == null || lastKey != key;
        build = callback;
        lastKey = key;
        face = atlas;
        if (different) SetMaterialDirty();
        if (update) SetVerticesDirty();
    }

    protected override void OnPopulateMesh(VertexHelper output)
    {
        output.Clear();
        if (build == null || !build(output)) return;
        var vertex = UIVertex.simpleVert;
        Color32 tint = color;
        for (int i=0; i<output.currentVertCount; ++i)
        {
            output.PopulateUIVertex(ref vertex, i);
            vertex.color = tint;
            output.SetUIVertex(vertex, i);
        }
    }
}
