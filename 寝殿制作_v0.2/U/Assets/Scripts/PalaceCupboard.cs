using UnityEngine;

// Cosmetic leaves on the original V0.2 hide spot. Physics stays on the frame.
internal sealed class PalaceCupboard : MonoBehaviour
{
    Transform eye,left,right;
    Quaternion closedLeft,closedRight;
    float angle;
    public float OpenAngle=>angle;
    public void Bind(Transform a, Transform b)
    {
        left=a;right=b;
        closedLeft=a.localRotation;
        closedRight=b.localRotation;
    }
    void Start()
    {
        var walker=FindAnyObjectByType<LoopWalker>();
        if(walker)eye=walker.cam;
    }
    void LateUpdate()
    {
        if(!eye||!left||!right)return;
        Vector3 delta=eye.position-(left.position+right.position)*.5f;
        float d=new Vector2(delta.x,delta.z).magnitude;
        float aim=delta.y<0||delta.y>2.8f?0:Mathf.SmoothStep(0,103,Mathf.InverseLerp(2.15f,1.04f,d));
        angle=Mathf.MoveTowards(angle,aim,Time.deltaTime*390);
        left.localRotation=closedLeft*Quaternion.Euler(0,angle,0);
        right.localRotation=closedRight*Quaternion.Euler(0,-angle,0);
    }
}
