using UnityEngine;

public sealed partial class LoopWalker
{
    struct Command
    {
        public Vector2 move, look;
        public bool press, hold, sprint, toggleCrouch, lamp, hide, removePin;
        public void ReleaseEdges()
        {
            look = Vector2.zero;
            press = toggleCrouch = lamp = hide = removePin = false;
        }
    }

    float stamina = 100, acceleration, vertical, pitch, stride, gait, eye = 1.5f;
    float groundedTime, recoveryTime, waterCover, noise, footDelay;
    Vector3 lastFloor, hidePoint;
    float floorYaw;
    bool exhausted, crouching, running, hidden, moved, touched, atFinal, pressConsumed;
    string collision = "";

    Command ReadKeys()
    {
        float y = Input.GetAxisRaw("Mouse Y") * (settings.invertY ? 1 : -1);
        return new Command {
            move = new Vector2((Input.GetKey(KeyCode.D) ? 1 : 0) - (Input.GetKey(KeyCode.A) ? 1 : 0),
                (Input.GetKey(KeyCode.W) ? 1 : 0) - (Input.GetKey(KeyCode.S) ? 1 : 0)),
            look = new Vector2(Input.GetAxisRaw("Mouse X"), y) * settings.sensitivity,
            sprint = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift),
            toggleCrouch = Input.GetKeyDown(KeyCode.C) || Input.GetKeyDown(KeyCode.LeftControl),
            press = Input.GetKeyDown(KeyCode.E), hold = Input.GetKey(KeyCode.E),
            hide = Input.GetKeyDown(KeyCode.Space), lamp = Input.GetKeyDown(KeyCode.F),
            removePin = Input.GetKeyDown(KeyCode.X)
        };
    }

    void ResetMotion()
    {
        stamina = 100;
        exhausted = crouching = running = hidden = moved = touched = atFinal = pressConsumed = false;
        acceleration = vertical = pitch = stride = gait = footDelay = noise = groundedTime = 0;
        recoveryTime = waterCover = interactionTime = 0;
        shrine = -1;
        heldKey = "";
        collision = "";
        eye = 1.5f;
    }

    void Place(Vector3 feet, float yaw)
    {
        capsule.enabled = false;
        capsule.height = 1.62f;
        capsule.center = Vector3.up * .81f;
        transform.SetPositionAndRotation(feet + Vector3.up * .055f, Quaternion.Euler(0, yaw, 0));
        cam.localRotation = Quaternion.identity;
        cam.localPosition = Vector3.up * 1.5f;
        capsule.enabled = true;
        Physics.SyncTransforms();
        lastFloor = feet;
        floorYaw = yaw;
        vertical = -2;
        pitch = 0;
        eye = 1.5f;
        crouching = hidden = false;
        groundedTime = 0;
        acceleration = 0;
    }

    void Resize(bool low)
    {
        float height = low ? 1.02f : 1.62f;
        if (low == crouching) return;
        Vector3 foot = transform.position;
        if (!low && Physics.CheckCapsule(foot + Vector3.up * .88f, foot + Vector3.up * 1.36f,
            .245f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
        {
            Say("上面太低，先蹲着离开。", 1.8f);
            return;
        }
        capsule.height = height;
        capsule.center = Vector3.up * (height * .5f);
        crouching = low;
    }

    void Walk(Command command, float dt)
    {
        if (command.toggleCrouch && !hidden) Resize(!crouching);
        if (command.look.x != 0) transform.Rotate(0, command.look.x, 0);
        pitch = Mathf.Clamp(pitch + command.look.y, -86, 86);
        Vector2 axes = hidden ? Vector2.zero : Vector2.ClampMagnitude(command.move, 1);
        bool wantsMove = axes.sqrMagnitude > .001f;
        if (exhausted && stamina >= 25 && !command.sprint) exhausted = false;
        running = wantsMove && !crouching && command.sprint && !exhausted;
        acceleration = Mathf.MoveTowards(acceleration, running ? 1 : 0, dt / (running ? .8f : .15f));
        float speed = crouching ? 1.5f : Mathf.Lerp(2.6f, 4.2f, acceleration);
        Vector3 before = transform.position;
        var movement = (transform.right * axes.x + transform.forward * axes.y) * speed * rites.SpeedScale * book.MoveScale;
        if (capsule.isGrounded && vertical < 0) vertical = -3;
        vertical = Mathf.Max(vertical - 9.81f * dt, -20);
        capsule.Move((movement + Vector3.up * vertical) * dt);
        float distance = HorizontalDistance(before, transform.position);
        moved = distance > .02f * dt;
        float changeRate = running && moved ? -22 : moved ? 15 : 25;
        stamina = Mathf.Clamp(stamina + changeRate * dt, 0, 100);
        if (stamina <= 0 && !exhausted)
        {
            exhausted = true;
            running = false;
            sound?.Play("breath");
            Say("喘口气。松开疾跑键，等体力恢复。", 2.6f);
        }
        int located = level.Where(transform.position);
        if (located >= 0 && located != room) SetRoom(located);
        if (capsule.isGrounded && located >= 0 && transform.position.y >= -9.4f)
        {
            groundedTime += dt;
            if (groundedTime > .75f)
            {
                lastFloor = transform.position;
                floorYaw = transform.eulerAngles.y;
                groundedTime = 0;
            }
        }
        else groundedTime = 0;
        recoveryTime = located < 0 ? recoveryTime + dt : 0;
        if (transform.position.y < -10.4f || recoveryTime > 3)
        {
            Place(lastFloor, floorYaw);
            recoveryTime = 0;
            Say("脚下踏空，退回了上一处落脚点。");
            falls++;
        }
        if (command.move.sqrMagnitude > 0 && helpLeft > 7) helpLeft = 7;
        if (capsule.isGrounded) stride += distance;
        if (stride > (running ? 1.65f : crouching ? 1.23f : 1.47f) && footDelay <= 0)
        {
            stride = 0;
            footDelay = .2f;
            if (!crouching && !hidden)
            {
                bool wet = room == 1 && transform.position.y < 12.93f;
                sound?.Play(wet ? "wet" : running ? "run" : "step");
                Hear(transform.position, running ? 8 : 3);
            }
        }
        footDelay -= dt;
        eye = Mathf.MoveTowards(eye, hidden ? .77f : capsule.height - .12f, dt * 2.8f);
        gait += distance * 4.2f;
        float bob = settings.gentleMotion || hidden || !moved ? 0 : Mathf.Sin(gait) * (running ? .023f : .009f);
        float sway = settings.gentleMotion || !rites.Dizzy || !moved ? 0 : .43f * Mathf.Sin(playedTime * 1.8f);
        cam.localPosition = Vector3.up * (eye + bob);
        cam.localEulerAngles = new Vector3(pitch, 0, sway);
    }

    void Hear(Vector3 position, float meters)
    {
        if (waterCover > 0) meters *= .5f;
        if (rites.Echo) meters *= 2;
        if (meters > 0) sentinels.Noise(position, meters);
    }

    void EmitAction(Vector3 point, float meters)
    {
        noise = Mathf.Max(noise, meters);
        Hear(point, meters);
    }

    void TickBook(float dt)
    {
        book.EyeHeight = eye;
        book.Tick(dt, room, journey.back, T.IsBack(room), transform.position, cam.forward, shrine >= 0,
            safeRead, journey.suspicion);
    }

    void UpdateLights()
    {
        float patina = 1 - Mathf.Min(4, journey.flips + rites.Dirt) * .0125f;
        T.Lighting(rites.Dark, settings.brightness * patina);
        torch.enabled = book.Lit;
        if (!book.Lit) return;
        torch.type = LightType.Point;
        torch.range = book.Moss ? (rites.LocalBack ? 1.65f : 2.65f) : book.Shaded ? 4.4f : 10;
        torch.intensity = book.Moss ? 2.6f : book.Shaded ? 3.6f : 11;
        torch.color = book.Moss ? (rites.LocalBack ? new Color(.96f, .23f, .2f) : new Color(.27f, .96f, .74f)) :
            book.WhiteFlame ? new Color(.82f, .92f, 1) : new Color(1, .59f, .23f);
        torch.transform.localPosition = new Vector3(.18f, -.22f, .18f);
    }

    void Simulate(Command command, float dt)
    {
        if (dt <= 0 || mode != ScreenMode.Playing) return;
        messageLeft -= dt;
        savedLeft -= dt;
        hintLeft -= dt;
        helpLeft -= dt;
        warmup -= dt;
        wakeFade = Mathf.MoveTowards(wakeFade, 0, dt * 1.35f);
        whiteFade = Mathf.MoveTowards(whiteFade, 0, dt * 1.9f);
        waterCover = Mathf.Max(0, waterCover - dt);
        timeInRoom += dt;
        timeSinceCheckpoint += dt;
        journey.seconds += dt;
        playedTime += dt;
        T.AdvanceDoor(dt);
        if (change != Change.None) { AdvanceTransition(dt); return; }
        if (rites.Locked) { HandleRule(rites.Tick(new RiteInput { dt = dt, room = room })); return; }
        Walk(command, dt);
        CheckCheckpoint();
        TickBook(dt);
        UpdateFocus();
        Interact(command, dt);
        if (change != Change.None || mode != ScreenMode.Playing) return;
        int oldRoom = rites.Room;
        var verdict = rites.Tick(new RiteInput {
            dt = dt, room = room, position = transform.position, forward = cam.forward,
            moving = moved, running = running, crouching = crouching, hidden = hidden,
            safe = inShelter, lit = book.Lit, white = book.WhiteFlame || sentinels.WhiteLight, wet = book.Masked,
            smoke = book.Smoke, touched = touched, noise = noise, crowbar = book.Has("R11-A")
        });
        touched = false;
        noise = 0;
        HandleRule(verdict);
        if (change != Change.None || rites.Locked) return;
        if (rites.Room != oldRoom) decor?.Refresh(rites, journey);
        bool caught = sentinels.Tick(dt, new SentinelFrame {
            Feet = transform.position, Room = room, Depth = journey.Depth, Crouch = crouching, Running = running,
            Amplitude = rites.Amplitude, Safe = inShelter || warmup > 0, Hidden = hidden, HidePoint = hidePoint,
            Disguise = book.Disguised, Ritual = room == 1 || room == 5 || room == 7,
            Violation = verdict.alert, Smoke = rites.Smoke, Dark = rites.Dark, Glare = rites.Glare, Lamp = book.Lit,
            WhiteFlame = book.WhiteFlame, Shaded = book.Shaded, Veil = book.Screened, Hard = rites.InSub
        });
        if (sentinels.Exposed && hidden)
        {
            hidden = false;
            Say("藏身处暴露了。", 1.8f);
        }
        if (caught)
        {
            journey.captures++;
            sound?.Play("caught");
            HandleRule(rites.Capture());
        }
        UpdateLights();
        decor?.Step(dt, rites, journey, room, book, timeInRoom);
    }

    void HandleRule(RiteEvent verdict)
    {
        if (verdict.alert || verdict.discovered)
        {
            journey.offences++;
            sound?.Play("error");
            if (verdict.discovered) Save("暗规");
        }
        if (verdict.cough) Hear(transform.position, 8);
        if (!string.IsNullOrEmpty(verdict.message)) Say(verdict.message);
        switch (verdict.action)
        {
            case RiteAction.None: return;
            case RiteAction.MainFlip:
                BeginTransition(rites.Locked ? Change.BrokeRule : Change.Caught);
                break;
            default:
                localEvent = verdict;
                BeginTransition(Change.Local);
                break;
        }
    }

    void ReturnToAnchor()
    {
        if (rites.InSub)
        {
            HandleRule(rites.Capture());
            return;
        }
        journey.ending = "";
        ResetMotion();
        T.Sluice(journey.drained ? 1 : 0, journey.drained);
        SpawnAtShrine();
        SyncSystems();
        wakeFade = 1;
        Say("灯火还在。长按 E 才会翻面。", 3.5f);
        Save("回到灯龛");
    }

    void BeginTransition(Change type)
    {
        change = type;
        transitionLength = type == Change.Local ? .6f : 1;
        transitionLeft = transitionLength;
        interactionTime = 0;
        heldKey = "";
        pressConsumed = true;
        hidden = false;
        sound?.Play(type == Change.Local ? "reverse" : "bell");
        Show(ScreenMode.Playing);
    }

    void AdvanceTransition(float dt)
    {
        transitionLeft -= dt;
        whiteFade = Mathf.SmoothStep(0, 1, 1 - transitionLeft / transitionLength);
        if (transitionLeft > .0001f) return;
        var reason = change;
        change = Change.None;
        whiteFade = 1;
        if (reason == Change.Local)
        {
            CompleteLocal();
            return;
        }
        journey.flips++;
        journey.back = !journey.back;
        journey.suspicion = Mathf.Min(100, journey.suspicion + 1);
        ResetMotion();
        pressConsumed = true;
        T.SetWorld(journey.back, journey.flips);
        T.Door(journey.stairUnlocked, true);
        if (reason == Change.Continue)
        {
            journey.circles++;
            SpawnStart();
        }
        else SpawnAtShrine();
        SyncSystems();
        var cause = reason == Change.Caught ? "被擒" : reason == Change.BrokeRule ? "失仪" :
            reason == Change.Continue ? "月光井" : "灯龛";
        Say(cause + " · " + (journey.back ? "反面" : "正面") + "　门还在原处，陈设已换到另一侧。", 4.5f);
        Save("主环翻面");
    }

    void CompleteLocal()
    {
        int chamber = rites.Room;
        T.SetLocal(chamber, rites.LocalBack);
        sentinels.RoomFlip(chamber, rites.LocalBack, rites.PatrolReversed);
        Place(localEvent.target, localEvent.yaw);
        int exitRoom = level.Where(localEvent.target);
        SetRoom(exitRoom >= 0 ? exitRoom : chamber);
        if (localEvent.action == RiteAction.Drop) stamina = 100;
        if (localEvent.action == RiteAction.Reverse) journey.secrets++;
        if (localEvent.action == RiteAction.Hard || localEvent.action == RiteAction.Reverse)
        {
            journey.escapes++;
            rites.ResetMain(room, journey.back, journey.Depth);
        }
        shrine = CurrentShrine();
        TickBook(0);
        UpdateLights();
        decor?.Refresh(rites, journey);
        warmup = 1.5f;
        UpdateFocus();
        Say(localEvent.message, 3);
        Save(rites.InSub ? "子环" : "归环");
    }

    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        if (simulation && hit.normal.y < .5f) collision = hit.collider.name;
    }
}
