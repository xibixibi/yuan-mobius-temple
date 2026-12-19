using UnityEngine;

public sealed partial class LoopWalker
{
    enum Focus { Nothing, Door, Shrine, Item, Sluice, End, Clock, Bars, Sign }
    Focus focus;
    string item, prompt = "", heldKey = "", hideLabel = "";
    float interactionTime, interactionLength;
    bool finalChoice;
    Vector3 nearHide;
    static readonly Vector3 ClockCenter = new Vector3(0, 0, -105.5f);
    static readonly Vector3 IronBars = new Vector3(0, -9, -6.89f);

    bool LampCollected => book.Has("R09-A") || book.IsPlaced("R09-A") || book.IsStored("R09-A");

    int CurrentShrine()
    {
        if (rites != null && rites.InSub) return -1;
        for (int i = 0; i < level.lamps.Length; ++i)
        {
            Vector3 point = T.Mir(level.lamps[i].P);
            if (Mathf.Abs(point.y - transform.position.y) < .9f && HorizontalDistance(point, transform.position) < 2.22f)
                return i;
        }
        return -1;
    }

    void CheckCheckpoint()
    {
        int now = CurrentShrine();
        if (now != shrine)
        {
            shrine = now;
            if (now >= 0)
            {
                journey.anchor = now;
                Save(level.lamps[now].label + "灯龛");
                sound?.Play("kindle");
            }
        }
        if (AtLamp && !atFinal && !rites.InSub)
        {
            journey.reachedLamp = true;
            Save("结算灯");
            sound?.Play("secret");
        }
        atFinal = AtLamp;
    }

    void FindHide()
    {
        hideLabel = "";
        if (rites.InSub || inShelter) return;
        float closest = 2.05f;
        foreach (var mark in level.marks)
        {
            if (mark.kind != "藏点") continue;
            var target = LevelD.Mirror(mark.P, T.IsBack(room));
            if (Mathf.Abs(target.y - transform.position.y - .85f) > 1.25f) continue;
            float distance = HorizontalDistance(transform.position, target);
            if (distance >= closest) continue;
            Vector3 delta = target - cam.position;
            if (Physics.Raycast(cam.position, delta.normalized, out var obstacle, delta.magnitude - .12f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            {
                string id = obstacle.collider.name;
                if (id.Contains("墙") || id.Contains("门扇") || id.Contains("楼板")) continue;
            }
            nearHide = target;
            hideLabel = mark.label.Substring(3);
            closest = distance;
        }
    }

    void UpdateFocus()
    {
        FindHide();
        focus = Focus.Nothing;
        prompt = "";
        item = null;
        if (hidden || rites.Locked) return;
        Vector3 pos = transform.position;
        bool atDoor = !T.unlocked && Mathf.Abs(pos.x) < 1.42f && Mathf.Abs(pos.y) < 1.05f &&
            Mathf.Abs(pos.z + 118.46f) < 2.45f;
        if (atDoor)
        {
            focus = Focus.Door;
            prompt = pos.z > -118.46f ? "拨开门闩" : "查看门闩";
            return;
        }
        if (AtLamp && !rites.InSub)
        {
            if (!journey.grille && HorizontalDistance(pos, IronBars) < 1.46f && cam.forward.z > .18f)
            {
                focus = Focus.Bars;
                prompt = book.Has("R11-A") ? "撬开出口的铁栅" : "查看铁栅";
            }
            else
            {
                focus = Focus.End;
                prompt = "触碰结算灯";
            }
            return;
        }

        if (shrine >= 0)
        {
            focus = Focus.Shrine;
            prompt = "按住翻面　·　B 寄存与添油";
        }
        item = book.FindNearby();
        bool facingWheel = room == 12 && Mathf.Abs(pos.y + 5.5f) < .9f &&
            HorizontalDistance(pos, TempleLoop.WheelCenter) < 2.35f &&
            Vector3.Dot(cam.forward, (TempleLoop.WheelCenter - cam.position).normalized) > .33f;
        if (facingWheel && (book.Has("R13-A") || book.PinInserted || item == null))
        {
            focus = Focus.Sluice;
            if (!book.PinInserted) prompt = book.Has("R13-A") ? "装入闸轮插销" : "检查闸轮轴孔";
            else if (!journey.drained) prompt = "按住转动闸轮　·　X 取回插销";
            else prompt = "水闸已开　·　取回插销";
        }
        else if (item != null)
        {
            focus = Focus.Item;
            prompt = book.Prompt(item);
        }
        else if (room == 7 && T.unlocked && HorizontalDistance(pos, ClockCenter) < 3.22f &&
            Vector3.Dot(cam.forward, (ClockCenter + Vector3.up * 1.4f - cam.position).normalized) > .76f)
        {
            focus = Focus.Clock;
            prompt = "听仪轨钟　·　可提前结算";
        }
        else if (focus == Focus.Nothing)
        {
            var sign = T.Sign(room).position + Vector3.up * 1.3f;
            if (Vector3.Distance(cam.position, sign) < 2.5f &&
                Vector3.Dot(cam.forward, (sign - cam.position).normalized) > .52f)
            {
                focus = Focus.Sign;
                prompt = "细读仪轨牌";
            }
        }
    }

    void Interact(Command command, float dt)
    {
        if (command.hide && (hidden || hideLabel.Length > 0))
        {
            hidden = !hidden;
            interactionTime = 0;
            if (hidden)
            {
                hidePoint = nearHide;
                Resize(true);
                Say("屏住呼吸。若被看见躲入，守卫会来翻查。", 2.8f);
            }
            else Say("已离开藏点。", 1.2f);
            sound?.Play("hide");
            return;
        }
        if (hidden) return;
        if (command.lamp)
        {
            if (book.ToggleLamp()) sound?.Play("kindle");
            UpdateLights();
        }
        if (!command.hold) pressConsumed = false;
        if (command.removePin && focus == Focus.Sluice && book.PinInserted)
        {
            book.RetrievePin();
            interactionTime = 0;
            pressConsumed = true;
            return;
        }
        bool winding = focus == Focus.Sluice && book.PinInserted && !journey.drained;
        string key = winding ? "水闸" : focus == Focus.Shrine ? "灯龛" : "";
        if (heldKey != key || !command.hold)
        {
            if (heldKey == "水闸" && !journey.drained) T.Sluice(0, false);
            interactionTime = 0;
            heldKey = key;
        }
        if (pressConsumed) return;
        if (key.Length > 0 && command.hold)
        {
            interactionLength = winding ? (4 + rites.HoldExtra) * rites.HoldScale : 1.2f;
            interactionTime += dt;
            if (winding) T.Sluice(Mathf.Clamp01(interactionTime / interactionLength), false);
            if (interactionTime + .0001f < interactionLength) return;
            interactionTime = 0;
            pressConsumed = true;
            if (!winding) { BeginTransition(Change.Shrine); return; }
            journey.drained = true;
            book.ClearTraces();
            waterCover = 20;
            T.Sluice(1, true);
            touched = true;
            EmitAction(TempleLoop.WheelCenter, 8);
            sound?.Play("sluice");
            Say("急流冲掉了痕迹。水声能掩护你二十秒。", 4);
            Save("水闸");
            return;
        }
        if (!command.press) return;
        pressConsumed = true;
        switch (focus)
        {
            case Focus.Door:
                if (transform.position.z < -118.46f)
                {
                    journey.blocked = true;
                    sound?.Play("error");
                    Say("门闩在中枢大厅那侧。折回餐厅，长桌靠入口的一头有传菜梯。", 6);
                }
                else
                {
                    T.Door(true, false);
                    journey.stairUnlocked = true;
                    touched = true;
                    if (!book.SilentDoor) EmitAction(transform.position, 4);
                    sound?.Play("latch");
                    Say("门闩开了。沿来路回石阶间，从旋梯往下走。", 5);
                }
                Save("楼梯门");
                break;
            case Focus.End:
            case Focus.Clock:
                finalChoice = focus == Focus.End;
                Show(ScreenMode.Settlement);
                sound?.Play("kindle");
                break;
            case Focus.Bars:
                if (!book.Has("R11-A")) Say("栅条松了。杂役院的工具间有撬棍。");
                else
                {
                    touched = true;
                    journey.grille = true;
                    EmitAction(transform.position, 4);
                    sound?.Play("latch");
                    Say("栅条抬起了一截。远处传来溪水的声音。", 4);
                    Save("铁栅");
                }
                break;
            case Focus.Item:
                if (book.Interact(item))
                {
                    touched = true;
                    sound?.Play(item.EndsWith("-B") ? "secret" : "pickup");
                    UpdateFocus();
                }
                break;
            case Focus.Sluice:
                if (journey.drained && book.PinInserted) book.RetrievePin();
                else if (!book.Has("R13-A")) Say("轴孔里缺一根铜销。低头看看闸轮旁的工具匣。", 4);
                else if (book.InsertPin(TempleLoop.WheelCenter))
                {
                    touched = true;
                    sound?.Play("latch");
                    Say("插销卡紧了。松开 E，再按住直到进度条填满。");
                }
                break;
            case Focus.Sign:
                Show(ScreenMode.Inscription);
                sound?.Play("select");
                break;
        }
    }

    void Settle(bool trueChoice)
    {
        journey.ending = book.Ending(finalChoice, trueChoice);
        journey.achieved = MeritMask();
        Save("结局");
        sound?.Play("ending");
        Show(ScreenMode.Ending);
        RevealEnding();
    }

    string Objective()
    {
        if (rites.InSub) return rites.Hint;
        if (AtLamp) return "在结算灯前做出选择";
        if (room == 11) return book.Has("R12-B") ? "回到厨房，灶台旁有下行的石阶" : "在供品深处寻找母亲的童鞋";
        if (room == 14) return book.Has("R15-B") ? "离开棺列，沿水声去水闸室" : "从墓窖北口出去，或先寻找十六任卷宗";
        if (room == 12)
        {
            if (journey.drained) return "沿两侧石阶下到暗渠";
            if (book.PinInserted) return "面向闸轮，长按 E 放水";
            if (book.Has("R13-A")) return "停步对准闸轮装上插销，或从两侧下暗渠";
            return "闸轮旁有插销，停步放水可掩护脚步";
        }
        if (room == 13) return "过水上的木桥，向月光走";
        if (room == 8)
        {
            if (!LampCollected) return "走近亮着的灶台，接过老厨娘的油灯";
            if (book.IsStored("R09-A")) return "油灯寄存在灯龛。从灶台南面的门下楼";
            if (book.IsPlaced("R09-A")) return "油灯留在放下它的地方。从灶台南面的门下楼";
            return "走灶台南面的门，沿石阶下到杂役院";
        }
        if (room == 9) return journey.stairUnlocked ? "沿旋梯继续下行，寻找历代墓窖" : "先在中层走出石阶间，穿过杂役院";
        if (room == 10) return journey.stairUnlocked ? "回石阶间，下到墓窖" : "穿过杂役院，到大钟背后拨开门闩";
        if (room == 7) return journey.stairUnlocked ? "回石阶间，从旋梯下到墓窖" : "绕过仪轨钟，从大厅一侧拨开门闩";
        if (journey.blocked && !journey.stairUnlocked)
        {
            if (room == 3) return "找靠近长楼梯的传菜梯，从没有木箱的一侧下去";
            if (room == 6) return "沿旋梯折返，回到餐厅";
            if (room == 4 || room == 5) return "穿过授课厅，回餐厅找传菜梯";
        }
        if (room == 0) return journey.circles == 0 ? "走出寝殿，沿红毯前往圣堂" : "重走旧路，寻找被遗漏的证物";
        if (room == 1) return "从浅池中央涉水而过";
        if (room == 2) return "绕开旧轿，下楼去餐厅";
        if (room == 3) return "绕过长桌，穿过授课厅向圣堂走";
        if (room == 4) return "沿讲堂中央的红毯走向玫瑰窗";
        if (room == 5) return "绕过祭台，找到背后的大楼梯";
        return "沿旋梯下到中枢大厅";
    }
}
