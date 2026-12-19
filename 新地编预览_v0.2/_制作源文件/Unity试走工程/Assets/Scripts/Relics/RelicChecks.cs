using System;
using System.Text;
using UnityEngine;

public sealed partial class RelicBook
{
    // 不修改正在游玩的行囊和场景。失败抛出具体条件，便于批处理以非零码退出。
    public static string SelfTest(LevelD level)
    {
        int checks = 0;
        void Check(bool ok, string what)
        {
            if (!ok) throw new InvalidOperationException("道具验收失败　" + what);
            checks++;
        }
        var b = new RelicBook(level);
        var p = new Vector3(1.4f,13,-7);
        void Frame(int room = 0, bool back = false, bool local = false, bool lamp = true, bool safe = true, float dt = 0)
            => b.Tick(dt, room, back, local, p, Vector3.forward, lamp, safe, 20);
        RelicBook Load() => new RelicBook(level, JsonUtility.FromJson<RelicState>(JsonUtility.ToJson(b.State)));
        Check(All.Length == 45 && b.index.Count == 45, "道具数量");
        foreach (var d in All)
        {
            Frame(d.Room);
            Vector3 origin = b.Position(d.Id);
            Check(level.Where(origin) == d.Room, d.Id + " 落点");
            Frame(d.Room, false, true);
            Check(origin == b.Position(d.Id), d.Id + " 子环原位");
            Frame(d.Room, true, true);
            Check(LevelD.Mirror(origin, true) == b.Position(d.Id), d.Id + " 主环镜像");
            Check(b.Pickup(d.Id) && !b.Pickup(d.Id), d.Id + " 唯一性");
            if (d.Evidence)
                Check(!b.IsRead(d.Id) && !b.Drop(d.Id) && !b.Store(d.Id), d.Id + " 证物夹");
            else
                Check(b.Store(d.Id) && !b.Has(d.Id), d.Id + " 可寄存");
        }
        Check(b.EvidenceCount == 15 && b.BagCount == 0 && b.StoredCount == 30 && b.TruthMask == 0, "三处物件分离");
        b = Load();
        Frame(lamp:false, safe:false);
        Check(!b.Read("R15-B") && !b.Withdraw("R09-A"), "非安全时刻与远程取回限制");
        Frame();
        int suspicion = 0, saves = 0;
        b.OnSuspicion = delta => suspicion += delta;
        b.OnSave = () => saves++;
        foreach (var d in All)
            if (d.Evidence)
            {
                int before = suspicion;
                Check(b.Read(d.Id) && !b.Read(d.Id) && suspicion == before + d.Doubt, d.Id + " 只读一次");
            }
        Check(saves == 15 && b.ReadCount == 15, "读毕存档");
        Check(b.TruthMask == 15 && b.CanTrue && b.ExtraText.Contains("寻神者值夜轮值牌"), "真相与附文");
        Frame(local:true);
        int beforeBack = suspicion;
        Check(b.Read("R01-B") && !b.Read("R01-B") && beforeBack == suspicion, "反面附记");
        foreach (string id in new[]{"R01-A","R11-C","R10-C","R13-A","R15-C","R09-A","R14-C","R03-C"})
            Check(b.Withdraw(id), id + " 取回");
        Check(b.BagCount == 8 && !b.Withdraw("R02-A") && !b.Pickup("R02-A"), "容量上限");
        Frame();
        Check(b.Use("R11-C") && b.Disguised && b.Use("R01-A") && b.HasHook, "穿戴与工具");
        Check(!b.Use("R15-C") && b.Use("R09-A") && b.Use("R15-C") && b.WhiteFlame, "白焰先决条件");
        Check(b.Entry("R15-C").count == 1 && b.Use("R15-C") && b.IsSpent("R15-C") && b.BagCount == 7, "有限用量");
        Check(b.InsertPin(new Vector3(0,-3.95f,-41.55f)) && b.PinInserted && !b.Has("R13-A"), "插销");
        float sound = 0;
        b.OnNoise = (point, radius) => sound = radius;
        Check(b.Use("R03-C") && sound == 10 && b.IsPlaced("R03-C"), "投掷");
        Vector3 landing = b.Position("R03-C");
        Check(b.Use("R10-C") && b.TryTrip(b.Position("R10-C")) && !b.TryTrip(b.Position("R10-C")), "绊索只触发一次");
        b = Load();
        Frame(back:true, local:true);
        Check(b.Disguised && b.HasHook && b.IsSpent("R15-C") && b.CanTrue && b.Entry("R01-B").backRead, "读档保留");
        Check(b.PinInserted && b.RetrievePin() && !b.RetrievePin() && b.Has("R13-A"), "插销可回收");
        Check(b.Position("R03-C") == LevelD.Mirror(landing,true) && b.Pickup("R03-C") && b.Pickup("R10-C"), "镜像落点回收");
        Check(b.Use("R14-C") && b.Moss && !b.WhiteFlame && b.Lit, "磷光苔与油灯互斥");
        Check(b.Withdraw("R12-C") && !b.Use("R12-C"), "反面供铃");
        Frame();
        b.OnNoise = (point, radius) => sound = radius;
        Check(b.Use("R12-C") && sound == 18 && b.Store("R12-C"), "正面供铃");
        Check(b.Withdraw("R02-C"), "取出皂角");
        Frame(local:true);
        Check(b.Use("R02-C") && b.Has("R02-C") && b.Use("R02-C") && b.TryTrip(b.Position("R02-C")), "反面握暖与布设");
        Check(b.Withdraw("R04-C") && b.Use("R04-C") && b.Smoke && b.IsSpent("R04-C"), "胡椒烟雾");
        Frame(dt:15);
        Check(!b.Smoke, "烟雾散去");
        foreach (string source in new[]{"R02-B","R03-B","R09-B"})
        {
            b = new RelicBook(level);
            Frame();
            Check(b.Ending(false,true) == "A" && b.Ending(true,true) == "B", "普通结局");
            Check(b.Pickup("R10-B") && b.Read("R10-B") && b.TruthMask == 2, "领用单");
            foreach (string id in new[]{"R15-B",source,"R06-B"}) Check(b.Pickup(id) && b.Read(id), id + " 来源");
            Check(b.TruthMask == 15 && !b.CanTrue && b.Ending(true,true) == "B", "缺鞋");
            Check(b.Pickup("R12-B") && b.CanTrue && b.Ending(true,false) == "B" && b.Ending(true,true) == "True", "分支选择");
        }
        b = new RelicBook(level);
        Frame();
        foreach (string id in new[]{"R15-B","R09-B","R12-B"}) Check(b.Pickup(id) && b.Read(id), id + " 最短条件");
        Check(b.CanTrue && b.ReadCount == 3 && b.BagCount == 0 && b.Ending(false,true) == "A", "三件证物无圈数门槛");
        return "道具与记忆　" + checks + " 项通过。45 件唯一，证物 15 件，含三种结局、镜像、寄存、耗材、机关与读档。";
    }

    // 以独立的空行囊验证物理地面，拒绝在桌面或棺盖上取物。调用者先切场景至对应的面。
    public string CheckReachability(bool back, Action<string,Vector3> record = null)
        => new RelicBook(level).ProbeGround(back,record);

    static bool Walkable(RaycastHit hit)
    {
        string n = hit.collider.name;
        return n.Contains("地面石板") || n.Contains("地面砖") || n.Contains("木地板") ||
            n.Contains("挑台石板") || n.Contains("台阶") || n.Contains("床阶") || n.Contains("祭台地面") ||
            n.Contains("平台石板") || n.Contains("院子铺石") || n.Contains("渠边石板") || n.Contains("走道石板") ||
            (n.Contains("课桌椅") && hit.point.y < 8.23f) || (n.Contains("供台") && hit.point.y < .69f) ||
            (n.Contains("钟座") && hit.point.y < .56f);
    }

    string ProbeGround(bool back, Action<string,Vector3> record)
    {
        var result = new StringBuilder();
        int hits = 0;
        foreach (var d in All)
        {
            Tick(0, d.Room, back, back, Vector3.zero, Vector3.forward, false, true, 20);
            Vector3 target = Position(d.Id);
            bool found = false;
            for (int k = 0; k < 96 && !found; k++)
            {
                float a = (k % 24) * Mathf.PI/12;
                float dist = 1.35f + (k/24 == 1 ? .47f : k/24 == 2 ? -.54f : k/24 == 3 ? .89f : 0);
                var probe = target + new Vector3(Mathf.Cos(a)*dist, .56f, Mathf.Sin(a)*dist);
                if (!Physics.Raycast(probe,Vector3.down,out var hit,3.22f,~4,QueryTriggerInteraction.Ignore)
                    || hit.normal.y < .68f || level.Where(hit.point) != d.Room || !Walkable(hit)) continue;
                Vector3 stand = hit.point + Vector3.up*.035f;
                if (d.Room == 8 && Mathf.Abs(stand.x)<2.12f && Mathf.Abs(stand.z+51.4f)<1f) continue;
                if (d.Room == 6 && Mathf.Abs(stand.x)<1.42f && Mathf.Abs(stand.z+118.46f)<2.45f) continue;
                if (Physics.CheckCapsule(stand+Vector3.up*.32f,stand+Vector3.up*1.34f,.253f,~4,QueryTriggerInteraction.Ignore)) continue;
                Vector3 eye = stand + Vector3.up*EyeHeight;
                Vector3 look = (target-eye).normalized;
                if (Physics.Raycast(eye,look,(target-eye).magnitude-.145f,~4,QueryTriggerInteraction.Ignore)) continue;
                Tick(0,d.Room,back,back,stand,look,false,true,20);
                if (FindNearby() != d.Id || !Interact(d.Id)) continue;
                record?.Invoke(d.Id,stand);
                result.AppendLine(d.Id + "　" + stand.ToString("F2") + "　" + hit.collider.name);
                found = true;
                hits++;
                if (!d.Evidence)
                {
                    Tick(0,d.Room,back,back,stand,look,true,true,20);
                    Store(d.Id);
                }
            }
            if (!found) result.AppendLine("未找到站位 " + d.Id + "　" + target.ToString("F2"));
        }
        return (back ? "反面 " : "正面 ") + hits + "/45\n" + result;
    }
}
