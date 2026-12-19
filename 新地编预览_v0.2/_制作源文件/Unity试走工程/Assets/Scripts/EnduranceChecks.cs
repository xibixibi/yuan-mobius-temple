using UnityEngine;

public sealed partial class LoopWalker
{
    // 同一局内连续走完六圈，所有状态变化均经正常移动、交互、行囊与结算命令。
    void EnduranceChecks()
    {
        StartJourney();
        falls=0;
        lastTestRoom=-1;
        int captures=0, breaks=0;
        void Mark(string text)
        {
            report.AppendLine($"{journey.seconds:F1} 秒　{text}　完整圈 {journey.circles}　环阶 {journey.Depth} {(journey.back?"反":"正")}　翻面 {journey.flips}　油 {book.State.fuel:F1}　{(book.Disguised?"粗布衣":"常服")}　{(book.Shaded?"已遮光":"无遮光")}　失仪 {journey.offences}　被擒 {journey.captures}");
        }
        void Go(float x,float s,string name) => WalkTo(T.Mir(new Vector3(x,transform.position.y,-s)),true,name);
        void Crouch(bool low)
        {
            if (crouching!=low) Simulate(new Command { toggleCrouch=true },TickSeconds);
            Check(crouching==low,"切换姿态");
        }
        void Take(string id)
        {
            Aim(book.Position(id));
            Check(focus==Focus.Item && item==id && !book.Has(id),"对准 "+id);
            // 无图形验收不生成道具美术，补核与实机拾取相同的遮挡体。
            Vector3 d=book.Position(id)-cam.position;
            if (Physics.Raycast(cam.position,d.normalized,out var hit,d.magnitude-.20f,
                Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))
            {
                string name=hit.collider.name;
                Check(!name.Contains("墙") && !name.Contains("门扇") && !name.Contains("楼板") &&
                    !name.Contains("顶拱") && !name.Contains("基层") && !name.Contains("柱身") &&
                    !name.Contains("地面"),id+" 被遮挡 "+name);
            }
            UseNow();
            Check(book.Has(id),"实取 "+id);
        }
        void Wear(string id)
        {
            OpenBook(0);
            Check(mode==ScreenMode.Bag && book.Use(id),"穿戴 "+id);
            CloseBook();
        }
        void Inventory()
        {
            bool mirror=T.back==journey.back && journey.back==((journey.flips&1)==1);
            for(int i=0;i<level.rooms.Length;i++) mirror &= T.IsBack(i)==journey.back;
            Check(mirror,"所有房间跟随当前主面");
            Check(T.unlocked && journey.stairUnlocked && journey.blocked,"跨圈保留门闩");
            Check(book.Has("R01-C") && book.Has("R09-A") && book.Has("R11-C") &&
                book.Has("R09-B") && book.IsRead("R09-B") && book.TruthMask==4,"用品与已阅证物保留");
        }
        void Resolve(Change reason,int anchor)
        {
            int n=journey.circles, flips=journey.flips;
            bool face=journey.back;
            Check(change==reason && journey.anchor==anchor,"翻面原因与最近灯龛");
            FinishTransition();
            Check(journey.circles==n && journey.flips==flips+1 && journey.back!=face &&
                journey.Depth==3 && shrine==anchor && CurrentShrine()==anchor && stamina==100 &&
                rites.Faults==0 && !rites.InSub && !sentinels.Chasing && sentinels.Awareness==0,
                "翻面后恢复并重置追逐");
            Check((transform.position-T.Mir(Respawn[anchor])).sqrMagnitude<.04f,"镜像灯龛复位位置");
            Inventory();
            Mark("恢复于"+level.lamps[anchor].label);
        }

        // 第六圈以较慢视角测试。每 0.56 秒重新看一次方位，按 20 度取整，转速上限每秒 180 度。
        void SlowLastCircle()
        {
            float heading=0;
            for (int i=0;i<8000 && !AtLamp && change==Change.None && mode==ScreenMode.Playing;i++)
            {
                if (i%28==0)
                {
                    var point=guide.Next(transform.position,room,journey.back,journey.blocked,
                        journey.stairUnlocked,LampCollected,book.Has("R12-B"));
                    var delta=point-transform.position;
                    heading=Mathf.Round(Mathf.Atan2(delta.x,delta.z)*Mathf.Rad2Deg/20)*20;
                }
                float turn=Mathf.DeltaAngle(transform.eulerAngles.y,heading);
                Simulate(new Command {
                    look=new Vector2(Mathf.Clamp(turn,-3.6f,3.6f),-pitch),
                    move=Mathf.Abs(turn)>45 ? Vector2.zero : Vector2.up
                },TickSeconds);
            }
            Check(AtLamp && change==Change.None && mode==ScreenMode.Playing && focus==Focus.End,
                "低频转向走完高环阶捷径");
            report.AppendLine("　末圈每 0.56 秒修正方位，按 20° 取整");
        }

        Go(-1.62f,6.18f,"床帐外缘");
        Take("R01-C");
        Wear("R01-C");
        Check(book.Shaded,"遮光帐布");
        FollowHint("从寝殿到锁门",-1,"门闩",true,-1);
        UseNow();
        Check(journey.blocked && !T.unlocked,"先从楼梯侧检查门闩");
        FollowHint("折返传菜梯",-1,"油灯",true,1);
        Take("R09-A");
        Check(book.Has("R09-A") && book.Lit,"接过点亮的油灯");
        Crouch(true);
        Go(2.72f,51.84f,"灶台侧边");
        var vault=level.Path("奉献库支线");
        Route(vault,1,2,true);
        Go(-.5f,47.6f,"碗柜过道");
        Go(-3.1f,48,"旧碗柜");
        Take("R09-B");
        Check(safeRead,"安全处可阅读");
        OpenBook(1);
        Check(book.Read("R09-B") && book.TruthMask==4,"阅读并登记证物");
        CloseBook();
        Go(-.5f,47.6f,"返回过道");
        Route(vault,2,0,true);
        Crouch(false);
        FollowHint("随指针到杂役院",10,"",true,-1);
        Go(0,68.9f,"院内北门");
        Crouch(true);
        Go(10.5f,68.9f,"沿墙走到晾衣场");
        Go(10.5f,72.08f,"晾衣绳北侧");
        Take("R11-C");
        Wear("R11-C");
        Go(10.5f,68.9f,"退出晾衣场");
        Go(0,68.9f,"返回中道");
        Crouch(false);
        Check(book.Disguised && book.Shaded,"穿上粗布衣并保持遮光");
        FollowHint("大厅开闩",-1,"门闩",true);
        UseNow();
        Inventory();
        Mark("打开捷径");

        for(int n=0;n<6;n++)
        {
            if (n>0)
            {
                bool face=journey.back;
                int flips=journey.flips;
                float fuel=book.State.fuel;
                bool lit=book.Lit, disguise=book.Disguised, shade=book.Shaded;
                Activate("继续下一圈");
                FinishTransition();
                Check(mode==ScreenMode.Playing && room==0 && journey.circles==n &&
                    journey.flips==flips+1 && journey.back!=face && journey.Depth==Mathf.Min(3,n),
                    "继续下一圈后回到寝殿");
                Check(Mathf.Abs(book.State.fuel-fuel)<.01f && book.Lit==lit &&
                    book.Disguised==disguise && book.Shaded==shade,"翻面保留油量、点灯与穿戴");
                Inventory();
            }
            if (n==1)
            {
                Wear("R01-C");
                Check(!book.Shaded && book.Disguised && book.WhiteFlame,"反面白焰与粗布衣");
            }
            if (n==2)
            {
                Wear("R11-C");
                Check(!book.Disguised && !book.Shaded && book.Lit,"只携灯前进");
            }
            if (n==3)
            {
                Check(!book.Lit && book.State.fuel==0,"灯油自然耗尽");
                Simulate(new Command { lamp=true },TickSeconds);
                Check(!book.Lit && book.State.fuel==0,"未到灯龛不能凭空点灯");
                Go(.6f,8.5f,"在铜栅旁停步");
                int before=journey.offences;
                for(int i=0;i<1200 && change==Change.None;i++) Simulate(default,TickSeconds);
                Check(rites.Locked && journey.offences==before+3,"三次失仪触发主环翻面");
                breaks++;
                Resolve(Change.BrokeRule,0);
            }
            if (n==4)
            {
                FollowHint("前往中枢大厅",7,"",true,-1);
                Go(0,114.2f,"进入大厅");
                Go(-8,112.4f,"绕向灯龛");
                Go(-10.15f,105.5f,"激活中枢灯龛");
                Check(shrine==2 && journey.anchor==2,"激活新的复位点");
                Go(-8.5f,105.5f,"离开灯龛走入巡路");
                for (int i=0;i<1400 && change==Change.None;i++)
                {
                    if (sentinels.Chasing && sentinels.Threat!=Vector3.zero)
                        Aim(sentinels.Threat+Vector3.up*1.3f);
                    else Simulate(default,TickSeconds);
                }
                captures++;
                Check(journey.captures==captures,"迎面停留让守卫捕获");
                Resolve(Change.Caught,2);
            }
            if (n==5)
            {
                Go(1.6f,12.5f,"沿铜栅侧边绕过衣柜");
                Go(5.8f,12.5f,"寝殿灯龛添油");
                Check(CurrentShrine()==0 && !book.Lit && book.State.fuel==0,"空灯抵达寝殿灯龛");
                Simulate(new Command { lamp=true },TickSeconds);
                Check(book.Lit && book.State.fuel>=299.9f,"灯龛续油点灯");
                Wear("R01-C");
                Check(book.Shaded && !book.Disguised,"遮光独立生效");
            }
            Mark("出发");
            if (n==5) SlowLastCircle();
            else FollowHint("抵达结算灯",-1,"结算灯",true,-1);
            UseNow();
            Check(mode==ScreenMode.Settlement && finalChoice && AtLamp,"抵达真正的结算灯");
            Check(falls==0 && journey.captures==captures && journey.flips==n+captures+breaks &&
                journey.circles==n && journey.offences==3*breaks && journey.escapes==0,"中途未发生额外翻面、失仪、越轨或失足");
            Inventory();
            Mark("抵达结算灯");
        }
        Activate("结算");
        Check(mode==ScreenMode.Ending && journey.ending=="B" && journey.circles==5 &&
            journey.flips==7 && journey.captures==1 && falls==0,"连续六圈后正常结算");
    }
}
