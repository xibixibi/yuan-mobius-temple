using System;
using UnityEngine;

public sealed partial class LoopWalker
{
    // 不取地编路径点。每一步只看玩家按 Q 时会得到的方位。
    // 先隔离验证各落点的可行性，再以完整主控连续走两圈，包含失仪、追捕和交互。
    void GuideChecks()
    {
        foreach (bool back in new[] { false, true })
        {
            NewScenario(back);
            int count = 0;
            void Segment(string name, Vector3 start, int destination, bool blocked = false,
                bool unlocked = false, string target = "")
            {
                journey.blocked = blocked;
                journey.stairUnlocked = unlocked;
                T.Door(unlocked,true);
                SetupAt(T.Mir(start));
                FollowHint(name,destination,target,false);
                count++;
            }
            Segment("长桌西侧去程",new Vector3(-3.6f,8,-57.6f),4);
            Segment("长桌西侧折返",new Vector3(-3.6f,8,-55),8,true);
            Segment("忏悔亭外",new Vector3(-9.8f,8,-91.8f),6);
            Segment("仪轨钟另一侧",new Vector3(9.4f,0,-104.5f),10,false,true);
            Segment("中枢灯龛去水闸",Respawn[2],12,false,true);
            Segment("墓窖外圈",new Vector3(9.5f,-5.5f,-56.6f),12,false,true);
            Segment("暗渠另一侧",new Vector3(3.9f,-9,-29.5f),-1,false,true,"结算灯");
            Segment("杂役院撬棍",new Vector3(13.5f,0,-71.1f),7);
            Segment("院中板车",new Vector3(-13.8f,0,-76.5f),7);
            Segment("奉献库货架",new Vector3(-5,0,-35.4f),-1,false,false,"童鞋");
            Segment("起点到锁门",level.rooms[0].Start,-1,false,false,"门闩");
            Segment("开闩后由上层直达",level.rooms[0].Start,-1,false,true,"结算灯");
            Segment("寝殿灯龛",Respawn[0],-1,false,false,"门闩");
            Segment("长楼梯灯龛",Respawn[1],-1,false,false,"门闩");
            Segment("中枢灯龛",Respawn[2],-1,true,false,"门闩");
            Segment("墓窖灯龛",Respawn[3],-1,true,true,"结算灯");
            Segment("锁门前折返到油灯",new Vector3(0,0,-119.56f),-1,true,false,"油灯");
            Segment("奉献库入口找童鞋",new Vector3(0,3.1f,-45.1f),-1,false,false,"童鞋");
            book.Pickup("R12-B");
            Segment("取童鞋后回厨房",new Vector3(0,0,-31.8f),8);
            book.Pickup("R09-A");
            Segment("厨房去大厅开闩",new Vector3(2.45f,3.2f,-52.55f),-1,true,false,"门闩");
            Segment("大厅到结算灯",new Vector3(0,0,-117),-1,true,true,"结算灯");
            Segment("寝殿至大楼梯",level.rooms[0].Start,6);
            Segment("长楼梯至餐厅",new Vector3(0,13,-28),3);
            Segment("餐厅到授课厅",new Vector3(0,8,-46),4);
            Segment("圣堂往大楼梯",new Vector3(0,8,-79),6);
            Segment("大楼梯折返",new Vector3(0,0,-119.95f),5,true);
            Segment("圣堂折返",new Vector3(0,8,-117),4,true);
            Segment("餐厅传菜梯",new Vector3(0,8,-61),8,true);
            Segment("厨房找杂役院",new Vector3(2.45f,3.2f,-52),10,true);
            Segment("院子进大厅",new Vector3(0,0,-68),7,true);
            Segment("大厅往门前",new Vector3(0,0,-93),-1,true,false,"门闩");
            Segment("大厅回院子",new Vector3(0,0,-117),10,true,true);
            Segment("院子经墓窖到水闸",new Vector3(0,0,-91),12,true,true);
            Segment("墓窖往水闸",new Vector3(0,-5.5f,-66),12,true,true);
            Segment("水闸走向结算",new Vector3(0,-5.5f,-45),-1,true,true,"结算灯");
            Check(count==35 && falls==0,"方向导引不得依赖失足复位");
            report.AppendLine($"{(back ? "反面" : "正面")}　Q 指向实走 {count} 段　未失足");
        }

        StartJourney();
        falls = 0;
        FollowHint("去程查看锁门",-1,"门闩",true,-1);
        UseNow();
        Check(journey.blocked && !T.unlocked,"锁门侧查看");
        FollowHint("折返找厨娘",-1,"油灯",true,1);
        UseNow();
        Check(book.Has("R09-A"),"按指示接过油灯");
        FollowHint("从大厅开门",-1,"门闩",true,-1);
        UseNow();
        Check(T.unlocked && journey.stairUnlocked,"门闩位置必须在大厅侧");
        FollowHint("首圈抵达结算灯",-1,"结算灯",true,-1);
        UseNow();
        Check(mode==ScreenMode.Settlement && finalChoice && journey.flips==0,"Q 导引首圈结算");
        Activate("继续下一圈");
        FinishTransition();
        FollowHint("反面走已开的门",-1,"结算灯",true,-1);
        UseNow();
        Check(mode==ScreenMode.Settlement && finalChoice && journey.back && journey.flips==1 &&
            journey.captures==0 && falls==0,"Q 导引两圈连续通过");
        report.AppendLine($"Q 指向连续通行两圈　每 0.28 秒调整方向至 15° 倍数　模拟 {journey.seconds:F1} 秒　失仪 {journey.offences}　被擒 {journey.captures}　失足 {falls}");
    }

    void FollowHint(string label, int destination, string target, bool full, int expectedSlope = 0)
    {
        Vector3 prior = transform.position, next = prior;
        float heading = 0;
        bool slopeSeen = expectedSlope==0;
        for (int step=0; step<8000; ++step)
        {
            next = guide.Next(transform.position,room,journey.back,journey.blocked,journey.stairUnlocked,
                LampCollected,book.Has("R12-B"));
            slopeSeen |= guide.Vertical==expectedSlope;
            if (room==destination || guide.AtTarget)
            {
                bool reached = room==destination;
                if (guide.AtTarget && destination<0 && target==guide.TargetName)
                {
                    if (target=="油灯" || target=="童鞋")
                    {
                        if (full) Aim(next);
                        else
                        {
                            Vector3 aim = next-cam.position;
                            float yaw = Mathf.Atan2(aim.x,aim.z)*Mathf.Rad2Deg;
                            float tilt = -Mathf.Asin(aim.normalized.y)*Mathf.Rad2Deg;
                            Walk(new Command { look = new Vector2(Mathf.DeltaAngle(transform.eulerAngles.y,yaw),
                                tilt-pitch) },TickSeconds);
                            TickBook(0);
                        }
                    }
                    UpdateFocus();
                    reached = target=="门闩" && focus==Focus.Door ||
                        target=="结算灯" && AtLamp && focus==Focus.End ||
                        target=="油灯" && focus==Focus.Item && item=="R09-A" ||
                        target=="童鞋" && focus==Focus.Item && item=="R12-B";
                }
                Check(reached && slopeSeen,label+(slopeSeen ? "　引导终点应能直接交互或进入目标房间" : "　缺少楼梯方向提示"));
                report.AppendLine($"　{label}　{step*TickSeconds:F1} 秒　{level.rooms[room].name}　{transform.position:F2}");
                return;
            }
            Vector3 d = next - transform.position;
            // 连续通关按人手看指针的节奏修正，避免只能逐帧精确转向才能通过的路线。
            if (!full || step%14==0)
            {
                heading = Mathf.Atan2(d.x,d.z)*Mathf.Rad2Deg;
                if (full) heading = Mathf.Round(heading/15)*15;
            }
            float turn = Mathf.DeltaAngle(transform.eulerAngles.y,heading);
            var command = new Command {
                look = new Vector2(Mathf.Clamp(turn,-5,5),-pitch),
                move = Mathf.Abs(turn)>45 ? Vector2.zero : Vector2.up
            };
            if (full) Simulate(command,TickSeconds);
            else Walk(command,TickSeconds);
            if (change!=Change.None || mode!=ScreenMode.Playing)
                throw new InvalidOperationException(label+"　意外转场 "+change+"　"+Diagnostic());
            if (step%110==109)
            {
                if ((transform.position-prior).sqrMagnitude<.04f) break;
                prior = transform.position;
            }
        }
        throw new InvalidOperationException(label+"　Q 指向后受阻　下一点 "+next+"　"+Diagnostic());
    }
}
