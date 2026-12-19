using System.Collections.Generic;
using UnityEngine;

public sealed partial class RelicBook
{
    const int Rows = 8;
    const int W = 1176, H = 748;
    int page, selected;
    float uiScale, left, top;
    readonly List<RelicDef> visible = new List<RelicDef>();
    TempleCanvas panel;
    Font panelFont;
    public Texture Seal;
    int openedFrame, keyFrame = -1;
    static readonly Color Ink = new Color(.064f,.092f,.148f,.95f);
    static readonly Color Gold = new Color(.88f,.702f,.415f);
    static readonly Color Bone = new Color(.969f,.928f,.818f);
    static readonly Color Cyan = new Color(.671f,.88f,.92f);
    static readonly Color Haze = new Color(.647f,.712f,.74f);
    static readonly Color Hairline = new Color(.88f,.702f,.415f,.34f);
    static readonly Color LitPanel = new Color(.81f,.675f,.451f,.093f);
    static readonly string[] PageTitles = { "行　囊", "证物夹", "记忆册", "寄　存" };
    static readonly string[] Numerals = { "壹", "贰", "叁", "肆" };
    Color Accent => localBack ? Cyan : Gold;

    public void Open(int page = 0)
    {
        openedFrame = Time.frameCount;
        this.page = page == 3 && !atLamp ? 0 : Mathf.Clamp(page, 0, 3);
        notice = "";
        selected = 0;
        RefreshList();
        if (this.page == 1)
        {
            int first = visible.FindIndex(d => !IsRead(d.Id));
            if (first >= 0) selected = first;
        }
    }

    void RefreshList()
    {
        visible.Clear();
        for (int i = 0; i < All.Length; ++i)
        {
            if (page == 3 ? entries[i].place == RelicPlace.Stored :
                entries[i].place == RelicPlace.Carried && All[i].Evidence == (page == 1))
                visible.Add(All[i]);
        }
        selected = Mathf.Clamp(selected, 0, Mathf.Max(0, visible.Count-1));
    }

    Rect Area(float x, float y, float w, float h) => new Rect(
        Mathf.Round(left+x*uiScale), Mathf.Round(top+y*uiScale),
        Mathf.Max(1,Mathf.Round(w*uiScale)), Mathf.Max(1,Mathf.Round(h*uiScale)));

    void Paint(float x, float y, float w, float h, Color color)
    {
        panel.Paint(Texture2D.whiteTexture, Area(x,y,w,h), color);
    }

    void Write(float x,float y,float w,float h,string text,int size,Color tint, TextAnchor align = TextAnchor.MiddleLeft)
    {
        panel.Text(text, Area(x,y,w,h), panelFont, Mathf.Max(10,Mathf.RoundToInt(size*uiScale)), tint, align);
    }

    bool Button(float x,float y,float w,float h,string text,bool primary = false,bool enabled = true)
    {
        Rect rect = Area(x,y,w,h);
        bool hot = enabled && rect.Contains(panel.Mouse);
        var tint = hot ? Bone : primary ? Accent : Haze;
        Paint(x,y,w,h, enabled && primary ? tint : hot ? LitPanel : new Color(1,1,1,.04f));
        Paint(x,y+h-1,w,1,enabled && hot ? Accent : Hairline);
        Write(x,y,w,h,text,20,enabled && primary ? Ink : enabled ? tint : new Color(.45f,.51f,.54f),TextAnchor.MiddleCenter);
        return enabled && openedFrame != Time.frameCount && panel.Button(rect);
    }

    void HandleKeys()
    {
        if (openedFrame == Time.frameCount || keyFrame == Time.frameCount) return;
        keyFrame = Time.frameCount;
        bool Press(KeyCode key) => Input.GetKeyDown(key);
        int tabs = atLamp ? 4 : 3;
        if (Press(KeyCode.LeftArrow)) { Open((page+tabs-1)%tabs); return; }
        if (Press(KeyCode.RightArrow)) { Open((page+1)%tabs); return; }
        bool enter = Press(KeyCode.Return) || Press(KeyCode.KeypadEnter) || Press(KeyCode.Alpha1);
        if (page == 2)
        {
            if (enter) Open(1);
            return;
        }
        RefreshList();
        if (visible.Count == 0) return;
        int old = selected;
        if (Press(KeyCode.DownArrow)) selected = (selected+1)%visible.Count;
        if (Press(KeyCode.UpArrow)) selected = (selected+visible.Count-1)%visible.Count;
        if (Press(KeyCode.PageDown)) selected = Mathf.Min(visible.Count-1,selected+Rows);
        if (Press(KeyCode.PageUp)) selected = Mathf.Max(0,selected-Rows);
        if (old != selected) notice = "";
        var def = visible[selected];
        string id = def.Id;
        if (page == 1)
        {
            if (enter && IsRead(id) && (!localBack || def.Note == "" || Entry(id).backRead)) Open(2);
            else if (enter) Read(id);
        }
        else if (page == 3)
        {
            if (enter) Withdraw(id);
        }
        else if (enter) Use(id);
        else if (Press(KeyCode.Alpha2)) Use(id,true);
        else if (Press(KeyCode.Alpha3)) Drop(id);
        else if (Press(KeyCode.Alpha4)) Store(id);
    }

    public void Draw(Font font, TempleCanvas ui)
    {
        panel = ui;
        panelFont = font;
        HandleKeys();
        uiScale = Mathf.Min(Screen.width / (W+88f), Screen.height / (H+50f));
        left = (Screen.width-W*uiScale)*.5f;
        top = (Screen.height-H*uiScale)*.5f;

        ui.Paint(Texture2D.whiteTexture,new Rect(0,0,Screen.width,Screen.height),new Color(.008f,.018f,.038f,.67f));
        Paint(0,0,W,H,Ink);
        Paint(0,0,W,1,Hairline);
        Paint(0,H-1,W,1,Hairline);
        for (int i = 0; i < 2; i++)
        {
            float x = i == 0 ? 0 : W-1;
            Paint(x,0,1,H,Hairline);
            Paint(x,0,1,27,Gold);
            Paint(x,H-27,1,27,Gold);
            Paint(i == 0 ? 0 : W-69,0,69,1,Gold);
            Paint(i == 0 ? 0 : W-69,H-1,69,1,Gold);
        }
        for (int i = 0; i < PageTitles.Length; ++i)
        {
            float x = 39+149*i;
            Rect tab = Area(x,19,132,65);
            bool enabled = i != 3 || atLamp;
            bool hot = enabled && tab.Contains(ui.Mouse);
            Write(x,19,132,65,PageTitles[i],page == i ? 30 : 24,
                !enabled ? new Color(.42f,.48f,.52f) : i == page ? Accent : hot ? Bone : Haze,TextAnchor.MiddleCenter);
            if (page == i) Paint(x+12,81,108,3,Accent);
            if (enabled && openedFrame != Time.frameCount && ui.Button(tab)) Open(i);
        }
        Write(682,23,301,55,(localBack ? "反 面" : "正 面") + "　·　疑心 " + suspicion,21,Accent,TextAnchor.MiddleRight);
        bool close = Button(1014,30,119,43,"返回  Esc");
        Paint(44,86,W-88,1,Hairline);
        if (page == 2) DrawMemories();
        else DrawItems();
        Paint(44,675,W-88,1,Hairline);
        string hint = page == 2 ? "读过的证物和记忆会随你进入下一圈。" :
            page == 1 ? "证物不占行囊。安全时可翻阅，在反面还能读到附记。" :
            atLamp ? "灯龛可寄存任意数量的物件。" : "在灯龛可寄存和取回物件。放在地上的物件可拾回。";
        Write(48,681,846,29,notice.Length > 0 ? notice : hint,18,notice.Length > 0 ? Bone : Haze);
        Write(48,710,850,28,"左右切换页签　·　上下选择　·　回车确认　·　PgUp / PgDn 翻页",16,Haze);
        Write(882,686,245,46,"行囊 " + BagCount + " / 8　·　寄存 " + StoredCount,19,Haze,TextAnchor.MiddleRight);
        if (close) OnClose?.Invoke();
    }

    void DrawItems()
    {
        RefreshList();
        string title = page == 3 ? "灯龛所存　" + StoredCount : page == 1
            ? "已阅　" + ReadCount + " / " + EvidenceCount : "随身物件　" + BagCount + " / 8";
        Write(51,102,333,45,title,20,Accent);
        Paint(520,116,1,529,Hairline);
        int slice = selected / Rows, pages = Mathf.Max(1, (visible.Count+Rows-1)/Rows);
        if (pages > 1)
        {
            if (Button(350,104,43,38,"上",false,slice > 0)) selected = (slice-1)*Rows;
            Write(394,104,59,38,(slice+1)+" / "+pages,17,Haze,TextAnchor.MiddleCenter);
            if (Button(454,104,43,38,"下",false,slice+1 < pages)) selected = (slice+1)*Rows;
            if (panel.Scroll != 0 && Area(42,149,465,515).Contains(panel.Mouse))
            {
                selected = Mathf.Clamp(slice+(panel.Scroll > 0 ? 1 : -1),0,pages-1)*Rows;
                notice = "";
            }
        }
        for (int r = 0; r < Rows; ++r)
        {
            int i = slice*Rows+r;
            float y = 156 + r*62;
            var area = Area(44,y,452,57);
            Paint(44,y+58,452,1,new Color(.85f,.8f,.65f,.11f));
            if (i >= visible.Count)
            {
                if (page == 0) Write(62,y,410,57,"0" + (i+1) + "　　空",19,new Color(.354f,.438f,.47f));
                continue;
            }
            var d = visible[i];
            var e = Entry(d.Id);
            bool focus = selected == i;
            if (focus || area.Contains(panel.Mouse))
                Paint(44,y,452,57,focus ? LitPanel : new Color(1,1,1,.055f));
            if (focus) Paint(44,y,3,57,Accent);
            Write(59,y,69,57,d.Category,18,d.Evidence ? Cyan : d.Kind == 'A' ? Gold : Haze);
            Write(131,y,243,57,d.Name,22,focus ? Bone : new Color(.815f,.828f,.802f));
            string status = d.Evidence ? !e.read ? "未读" : !e.backRead && localBack && d.Note != "" ? "有附记" : "已阅"
                : ToolId == d.Id ? "手持" : e.active ? "使用中" : d.Limited ? "× " + e.count : "";
            Write(366,y,112,57,status,18,e.read && !localBack ? Haze : Accent,TextAnchor.MiddleRight);
            if (openedFrame != Time.frameCount && panel.Button(area))
            {
                selected = i;
                notice = "";
            }
        }
        if (visible.Count == 0)
        {
            Write(561,258,526,62,page == 1 ? "还没有收起证物" : page == 3 ? "灯龛内空无一物" : "行囊是空的",29,Bone,TextAnchor.MiddleCenter);
            Paint(784,340,76,1,Hairline);
            Write(561,354,526,86,page == 1 ? "留意近处的青白微光。" : page == 3 ? "在行囊里选中一件物品，再按寄存。" :
                "走近闪着微光的物件，按 E 拾取。",20,Haze,TextAnchor.MiddleCenter);
            return;
        }
        DrawDetail(visible[selected]);
    }

    void DrawDetail(RelicDef d)
    {
        var e = Entry(d.Id);
        if (Seal) panel.Paint(Seal,Area(956,103,159,159),new Color(Accent.r,Accent.g,Accent.b,.18f));
        Write(561,113,561,38,level.rooms[d.Room].name + "　·　" + d.Category,19,Accent);
        Write(561,158,566,61,d.Name,35,Bone);
        Write(562,229,552,90,d.Detail,22,Haze,TextAnchor.UpperLeft);
        Paint(562,310,557,1,Hairline);
        if (d.Evidence)
        {
            if (!e.read)
            {
                Write(562,333,552,86,safe ? "尚未翻阅" : "眼下不安全，稍后再翻阅。",22,Haze);
                if (Button(561,589,221,51,"翻阅证物",true,safe)) Read(d.Id);
                return;
            }
            Write(562,331,552,109,d.Reading,23,Bone,TextAnchor.UpperLeft);
            if (e.backRead)
            {
                Write(562,452,552,30,"反面附记",18,Cyan);
                Write(562,491,552,84,d.Note,21,Bone,TextAnchor.UpperLeft);
            }
            else if (d.Note != "" && suspicion >= 30)
                Write(562,461,552,79,localBack ? "背面还有一段字。" : "翻到反面时，试着再读一遍。",20,Cyan);
            if (!e.backRead && d.Note != "" && localBack && Button(561,589,198,51,"翻看附记",true,safe))
                Read(d.Id);
            if (Button(910,589,209,51,"查看记忆册")) Open(2);
            return;
        }
        Write(562,329,552,33,"用　途",19,Accent);
        Write(562,376,553,109,Help(d),22,Bone,TextAnchor.UpperLeft);
        if (localBack && d.Reverse.StartsWith("反面"))
            Write(562,486,552,72,d.Reverse,20,Cyan,TextAnchor.UpperLeft);
        if (page == 3)
        {
            if (Button(561,589,215,51,"取回行囊",true,atLamp)) Withdraw(d.Id);
            return;
        }
        string other = Verb(d,true);
        if (Button(561,589,162,51,"1  " + Verb(d,false),true)) Use(d.Id);
        if (other != "" && Button(735,589,146,51,"2  " + other)) Use(d.Id,true);
        if (Button(895,589,106,51,"3  放下")) Drop(d.Id);
        if (Button(1013,589,106,51,"4  寄存",false,atLamp)) Store(d.Id);
    }

    string Help(RelicDef d)
    {
        switch (d.Id)
        {
            case "R01-A": case "R06-A": case "R07-A": case "R08-A": case "R14-A":
                return "拿在手中，能钩取近四米内高处或缝隙里的物件。";
            case "R02-A": return "在净足所、水闸室或暗渠舀水，同灶灰混合可以遮住痕迹。长柄还能钩取远物。";
            case "R03-A": case "R11-A": case "R15-A": return "拿在手中，可以撬取三米内夹在缝隙里的物件。";
            case "R04-A": return "可挑开缝隙取物，也可在点灯后用来探查灯芯。";
            case "R05-A": return "用它压住缝隙取物，或朝面前掷出，声响可以引开守卫。";
            case "R05-C": return "把记号留在脚边，翻面后也能找到。可擦去记号，或在别处重画。";
            case "R06-C": return "让本室的足迹显现三十秒。只能撒一次。";
            case "R07-C": return "用厚帘挡住视线。持帘时，脚步会慢下来。";
            case "R08-C": return "给油灯添油，或润滑本室的门轴。";
            case "R09-A": return "照亮暗处。可用帐布遮光，或用银粉燃起白焰。\n余油约 " + Mathf.CeilToInt(State.fuel) + " 秒。";
            case "R10-A": return "拿在手中撬取物件，也可叩击石面引开守卫。";
            case "R12-A": return "可当作重物撑开缝隙。放进行囊后，脚步会变慢。";
            case "R12-C": return "摇响或掷出，引守卫走向声源。掷出后可以拾回。";
            case "R13-A": return "在水闸室，将它插进闸轮轴孔。用完仍能取回。";
            case "R13-C": return "裹在油灯上减弱火光，也可蒙住口鼻防烟。";
            default: return d.Effect;
        }
    }

    void DrawMemories()
    {
        int mask = TruthMask;
        Write(49,109,729,40,"证物已阅　" + ReadCount + " / 15",20,Haze);
        Write(678,107,444,40,Has("R12-B") ? "母亲的童鞋　·　已收好" : "母亲的童鞋　·　尚未找到",19,Has("R12-B") ? Accent : Haze,TextAnchor.MiddleRight);
        for (int i = 0; i < 4; ++i)
        {
            bool known = (mask & 1 << i) != 0;
            float x = 47 + 551*(i%2), y = 169 + 243*(i/2);
            Paint(x,y,532,226,known ? new Color(.37f,.53f,.68f,.13f) : new Color(1,1,1,.023f));
            Paint(x,y,532,1,known ? Accent : Hairline);
            if (known && Seal) panel.Paint(Seal,Area(x+301,y+8,209,209),new Color(Accent.r,Accent.g,Accent.b,.096f));
            Write(x+25,y+15,55,55,Numerals[i],22,known ? Accent : Haze);
            Write(x+83,y+15,415,55,known ? TruthTitles[i] : "尚未想起",26,known ? Bone : Haze);
            if (known) Write(x+26,y+85,476,85,TruthLines[i],21,Bone,TextAnchor.UpperLeft);
            string linked = "";
            if (suspicion >= 85)
                foreach (var d in All)
                    if ((d.Truth & 1 << i) != 0 && IsRead(d.Id)) linked += (linked == "" ? "" : "　·　") + d.Name;
            if (linked != "") Write(x+26,y+170,480,40,linked,17,Cyan);
            else if (!known) Paint(x+26,y+117,98,1,Hairline);
        }
    }
}
