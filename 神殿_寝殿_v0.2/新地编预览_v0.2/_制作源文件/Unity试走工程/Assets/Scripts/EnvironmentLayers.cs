using UnityEngine;

[DisallowMultipleComponent]
public sealed class EnvironmentLayers : MonoBehaviour
{
    public GameObject[] pieces;
    public int[] kinds;
    public Transform[] contacts;
    bool reversed;
    int previous = -1;

    // PhysX boxes cannot inherit the negative x-scale of the visual content.
    // Their stable shell parent stays at unit scale. Reflect pivot and yaw exactly once.
    public void PoseContacts(bool back)
    {
        if(back==reversed)return;
        reversed=back;
        foreach (var t in contacts)
        {
            var pos=t.position;
            t.position=new Vector3(-pos.x,pos.y,pos.z);
            var q=t.rotation;
            t.rotation=new Quaternion(q.x,-q.y,-q.z,q.w);
        }
    }
    public void Apply(bool back, int soil)
    {
        int key = (back ? 8 : 0) | soil;
        if (key == previous) return;
        previous = key;
        for (int i=0; i<pieces.Length; ++i)
        {
            int k=kinds[i];
            var part=pieces[i];
            bool visible=k < 0 ? back==(k==-2) : soil>=k;
            if(part.activeSelf!=visible)part.SetActive(visible);
        }
    }
}