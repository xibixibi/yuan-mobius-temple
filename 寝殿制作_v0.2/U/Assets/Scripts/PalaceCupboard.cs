using UnityEngine;

// Keep the V0.2 hide spot and its diagonal approach free of the moving leaves.
internal sealed class PalaceCupboard : MonoBehaviour
{
    const float Open=122f, Ajar=28f;
    static PalaceCupboard active;
    Transform eye;
    Vector3 centre;
    Quaternion toCabinet;
    Leaf left,right;
    int steppedFrame=-1;
    public float OpenAngle=>Mathf.Min(left.angle,right.angle);

    sealed class Leaf
    {
        readonly Transform panel,contact;
        readonly Quaternion closed;
        readonly Bounds bounds;
        readonly float pivot,sign;
        public float angle { get; private set; }

        public Leaf(Transform panel,EnvironmentLayers rig,float pivot)
        {
            this.panel=panel;
            this.pivot=pivot;
            sign=-Mathf.Sign(pivot);
            closed=panel.localRotation;
            bounds=panel.GetComponent<MeshFilter>().sharedMesh.bounds;
            // A PhysX box must not inherit the visual group's negative X scale.
            // PoseContacts mirrors the proxy alongside the frame on every flip.
            contact=new GameObject("PC_Solid_"+panel.name).transform;
            contact.SetParent(rig.transform,false);
            contact.gameObject.AddComponent<BoxCollider>().size=bounds.size;
            int n=rig.contacts.Length;
            System.Array.Resize(ref rig.contacts,n+1);
            rig.contacts[n]=contact;
            Pose();
        }

        void Pose()
        {
            panel.localRotation=closed*Quaternion.Euler(0,sign*angle,0);
            contact.SetPositionAndRotation(panel.TransformPoint(bounds.center),
                Quaternion.LookRotation(panel.TransformVector(Vector3.forward),Vector3.up));
        }

        float DistanceSquared(Vector3 p,float degrees)
        {
            return bounds.SqrDistance(Quaternion.Euler(0,-sign*degrees,0)*p);
        }

        public bool Swing(Vector3 p,float target,float dt)
        {
            float next=Mathf.MoveTowards(angle,target,dt*(target>angle?480f:310f));
            if(next==angle)return false;
            // Project the capsule on the horizontal plane. At the 0.61 m outer
            // corner, 1.5 degrees sweeps <16 mm. Reserve 20 mm beyond radius.
            const float clearance=.27f+.02f;
            p.x-=pivot;
            p.y=bounds.center.y;
            float previous=angle, distance=DistanceSquared(p,angle);
            while(angle!=next)
            {
                float trial=Mathf.MoveTowards(angle,next,1.5f);
                float d=DistanceSquared(p,trial);
                // At an existing contact always allow the leaf to move away.
                if(d<clearance*clearance && d<distance)break;
                angle=trial;
                distance=d;
            }
            if(angle==previous)return false;
            Pose();
            return true;
        }
    }

    public void Bind(Transform a, Transform b)
    {
        var rig=GetComponentInParent<EnvironmentLayers>();
        centre=(a.localPosition+b.localPosition)*.5f;
        toCabinet=Quaternion.Inverse(a.localRotation);
        left=new Leaf(a,rig,(toCabinet*(a.localPosition-centre)).x);
        right=new Leaf(b,rig,(toCabinet*(b.localPosition-centre)).x);
        active=this;
    }
    void OnDestroy(){if(active==this)active=null;}
    void Start()
    {
        var walker=FindAnyObjectByType<LoopWalker>();
        if(walker)eye=walker.cam;
    }
    // Advance before the controller moves, including multiple walk steps per frame.
    public static void BeforeMove(Vector3 position,Vector3 velocity,float dt)
    {
        if(!active)return;
        active.steppedFrame=Time.frameCount;
        active.Tick(position,velocity,dt);
    }
    void LateUpdate()
    {
        // Free cameras and still captures need the same visual response.
        if(eye && steppedFrame!=Time.frameCount)Tick(eye.position,Vector3.zero,Time.deltaTime);
    }
    void Tick(Vector3 position,Vector3 velocity,float dt)
    {
        Vector3 p=toCabinet*(transform.InverseTransformPoint(position)-centre);
        float aim=0;
        if(p.y>-.25f && p.y<2.8f && p.z<.96f)
        {
            float front=Mathf.InverseLerp(-2.15f,-1.23f,p.z);
            float across=Mathf.InverseLerp(1.30f,.95f,Mathf.Abs(p.x));
            aim=Mathf.SmoothStep(0,Open,Mathf.Min(front,across));
            // Wait until the body clears the sill, then leave a narrow sight
            // gap. Start reopening on the first outward input, before contact.
            if(p.z>=.33f && Mathf.Abs(p.x)<.48f &&
               (toCabinet*transform.InverseTransformVector(velocity)).z>=-.05f)
                aim=Ajar;
        }
        bool moved=left.Swing(p,aim,dt);
        moved|=right.Swing(p,aim,dt);
        if(moved)Physics.SyncTransforms();
    }
}
