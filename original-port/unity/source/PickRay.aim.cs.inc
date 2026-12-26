private static Target ReadTarget(TargetDomain domain, string text)
{
    // 0x3cce90: the native API consumes UTF-16 code units, not a UTF-8 C string.
    if (string.IsNullOrEmpty(text)) return Target.None;
    unsafe { fixed (char* units = text) return Classify(domain, units, (UIntPtr)text.Length); }
}

private Target ReadPickupItem(string itemName)
{
    // 0x3cd480: identity cache, not string interning or case folding.
    if (!ReferenceEquals(_lastPickupItemName, itemName)) {
        _lastPickupItemName = itemName;
        _lastPickupItem = ReadTarget(TargetDomain.Item, itemName);
    }
    return _lastPickupItem;
}

private void Awake()
{
    // 0x3cd980; references come from Scene.unity.
    Image source = EButton_Pick ? EButton_Pick : EButton_Door;
    Canvas canvas = source ? source.GetComponentInParent<Canvas>(true) : null;
    if (canvas) promptCanvas = canvas.rootCanvas;
    doorPromptSize = PreparePrompt(EButton_Door, 0.65f);
    pickupPromptSize = PreparePrompt(EButton_Pick, 0.65f);
    winchPromptSize = PreparePrompt(EButtonWinch, 0.75f);
    _doorRay = GetComponent<DoorRay>();
    if (!_doorRay) _doorRay = FindObjectOfType<DoorRay>();
    _audioSource = GetComponent<AudioSource>();
    if (Player) _playerFH = Player.GetComponent<FallingHolder>();
    if (AmmoUI1) _ammoImg1 = AmmoUI1.GetComponent<Image>();
    if (AmmoUI2) _ammoImg2 = AmmoUI2.GetComponent<Image>();
    if (T_NeedShit) {
        _needShitTM = T_NeedShit.GetComponent<TextManager>();
        _needShitTMP = T_NeedShit.GetComponent<TMP_Text>();
    }
    if (T_HighlightItem) _highlightTMP = T_HighlightItem.GetComponent<TMP_Text>();
    if (H_SG) _sgAnim = H_SG.GetComponentInChildren<Animation>();
    if (H_DSH) _dshAnim = H_DSH.GetComponent<Animation>();
    if (EffectSpray) _sprayAudio = EffectSpray.GetComponent<AudioSource>();
    if (ElectricEffectBaton) _electricBatonAudio = ElectricEffectBaton.GetComponent<AudioSource>();
    _itemLayer = LayerMask.NameToLayer("Item");
    _defaultLayer = LayerMask.NameToLayer("Default");
}

internal bool TryInteractionHit(bool door, out RaycastHit hit)
{
    // 0x3d3c80: both scripts must read the *same* physics selection this frame.
    if (aimFrame != Time.frameCount) {
        aimFrame = Time.frameCount;
        ResolveInteraction();
    }
    hit = aimHit;
    return hit.collider && door == aimIsDoor;
}

private bool ClassifyInteraction(RaycastHit hit, bool doors, out bool isDoor)
{
    // 0x3d3e50: seeded items and the three pickup tags precede the live door name.
    isDoor = false;
    Collider col = hit.collider;
    bool inRange = (LayersIncluded.value & (1 << col.gameObject.layer)) != 0 && hit.distance <= RaycastDis;
    if (inRange && (col.TryGetComponent<ItemSeedData>(out _) ||
        (!col.isTrigger && hit.rigidbody && hit.rigidbody.TryGetComponent<ItemSeedData>(out _)) ||
        col.CompareTag("ammo") || col.CompareTag("arrow") || col.CompareTag("Shotgun2"))) return true;
    bool animated = col.TryGetComponent<AnimatedStuff>(out var anim);
    string live = animated ? anim.InteractionName : col.gameObject.name;
    if (doors && hit.distance <= _doorRay.RaycastDis && (DoorRay.IsInteraction(col, live) ||
        (animated && live == "ProcessState" && DoorRay.IsInteraction(col, anim.ClosedName)))) {
        isDoor = true;
        return true;
    }
    return inRange && ReadTarget(TargetDomain.Scene, live) != Target.None;
}

private bool IsPickup(Collider col)
{
    // 0x3d4460: unlike ClassifyInteraction this helper also tests the Item layer
    // and doesn't rule out triggers before looking up the rigidbody's seed data.
    return col.gameObject.layer == _itemLayer || col.TryGetComponent<ItemSeedData>(out _) ||
        (col.attachedRigidbody && col.attachedRigidbody.TryGetComponent<ItemSeedData>(out _)) ||
        col.CompareTag("ammo") || col.CompareTag("arrow") || col.CompareTag("Shotgun2");
}

private bool InPickupBox(Collider col, Ray ray, float limit)
{
    // 0x3d47e0: key box colliders use the collider ray. For everything else,
    // bound the eligible render meshes in the pickup root's local space.
    Rigidbody body = col.attachedRigidbody;
    Transform root = body ? body.transform : col.transform;
    if (col is BoxCollider && col.gameObject.layer == _itemLayer &&
        (col.name.IndexOf("key", StringComparison.OrdinalIgnoreCase) >= 0 ||
        (root.TryGetComponent<ItemSeedData>(out var seed) && !string.IsNullOrEmpty(seed.itemName) &&
        seed.itemName.IndexOf("key", StringComparison.OrdinalIgnoreCase) >= 0)))
        return col.Raycast(ray, out _, limit);
    root.GetComponentsInChildren(false, pickupParts);
    Matrix4x4 worldToRoot = root.worldToLocalMatrix;
    bool found = false;
    Bounds box = default;
    foreach (Renderer r in pickupParts) {
        if (!r || !r.enabled || (!(r is MeshRenderer) && !(r is SkinnedMeshRenderer)) ||
            (r.transform != root && r.GetComponentInParent<Rigidbody>() != body)) continue;
        Bounds b = r.localBounds;
        Vector3 lo = b.min, hi = b.max;
        Matrix4x4 m = worldToRoot * r.localToWorldMatrix;
        for (int n = 0; n < 8; n++) {
            Vector3 p = m.MultiplyPoint3x4(new Vector3((n & 1) == 0 ? lo.x : hi.x,
                (n & 2) == 0 ? lo.y : hi.y, (n & 4) == 0 ? lo.z : hi.z));
            if (found) box.Encapsulate(p);
            else { box = new Bounds(p, Vector3.zero); found = true; }
        }
    }
    if (!found) return col.Raycast(ray, out _, limit);
    Vector3 direction = worldToRoot.MultiplyVector(ray.direction);
    var local = new Ray(worldToRoot.MultiplyPoint3x4(ray.origin), direction);
    return box.IntersectRay(local, out float enter) && enter <= direction.magnitude * limit;
}

private bool TryPickupBox(Ray ray, int mask, float limit)
{
    // 0x3d5f20: a broad-phase result alone is never a pickup. Recast for visibility.
    int count = Physics.SphereCastNonAlloc(ray.origin, 0.6f, ray.direction, pickupHits,
        RaycastDis, LayersIncluded, QueryTriggerInteraction.Ignore);
    float best = float.PositiveInfinity;
    for (int i = 0; i < count; i++) {
        RaycastHit candidate = pickupHits[i];
        Collider col = candidate.collider;
        if (!IsPickup(col) || !InPickupBox(col, ray, limit)) continue;
        Vector3 v = Vector3.Lerp(candidate.point, col.bounds.center, 0.02f) - ray.origin;
        if (!Physics.Raycast(ray.origin, v, out RaycastHit visible, RaycastDis, mask, QueryTriggerInteraction.Ignore) ||
            visible.collider != col || !(visible.distance < best) || !ClassifyInteraction(visible, false, out _)) continue;
        aimHit = visible;
        aimIsDoor = false;
        best = visible.distance;
    }
    return aimHit.collider;
}

private void ResolveInteraction()
{
    // 0x3d6540: direct aim, pickup mesh box, optional pick-layer recast, then
    // a narrow angular fallback for non-pickup targets. Keep the original ranges.
    aimHit = default;
    bool doors = _doorRay && _doorRay.isActiveAndEnabled;
    float limit = doors ? Mathf.Max(RaycastDis, _doorRay.RaycastDis) : RaycastDis;
    int mask = LayersIncluded.value | (doors ? -5 : 0);
    Vector3 origin = transform.position, forward = transform.forward;
    var ray = new Ray(origin, forward);
    if (Physics.Raycast(origin, forward, out RaycastHit direct, limit, mask, QueryTriggerInteraction.Ignore)) {
        if (!IsPickup(direct.collider) && TryPickupBox(ray, mask, Mathf.Min(RaycastDis, direct.distance))) return;
        if (ClassifyInteraction(direct, doors, out aimIsDoor) &&
            (!IsPickup(direct.collider) || InPickupBox(direct.collider, ray, RaycastDis))) { aimHit = direct; return; }
        if ((LayersIncluded.value & (1 << direct.collider.gameObject.layer)) == 0 &&
            Physics.Raycast(origin, forward, out RaycastHit pick, RaycastDis, LayersIncluded, QueryTriggerInteraction.Ignore) &&
            ClassifyInteraction(pick, false, out aimIsDoor) &&
            (!IsPickup(pick.collider) || InPickupBox(pick.collider, ray, RaycastDis))) { aimHit = pick; return; }
    } else if (TryPickupBox(ray, mask, RaycastDis)) return;
    float best = float.PositiveInfinity;
    int count = Physics.SphereCastNonAlloc(origin, 0.105f, forward, nearbyHits, limit, mask, QueryTriggerInteraction.Ignore);
    for (int i = 0; i < count; i++) {
        RaycastHit hit = nearbyHits[i];
        Vector3 delta = hit.point - origin;
        float along = Vector3.Dot(delta, forward);
        if (!(along > 0f) || delta.sqrMagnitude > limit * limit || IsPickup(hit.collider)) continue;
        float score = (delta - forward * along).sqrMagnitude / (along * along);
        if (!(score < best && score <= 0.0025f) || !ClassifyInteraction(hit, doors, out bool door)) continue;
        Vector3 sight = Vector3.Lerp(hit.point, hit.collider.bounds.center, 0.01f) - origin;
        if (!Physics.Raycast(origin, sight, out RaycastHit visible, limit, mask, QueryTriggerInteraction.Ignore) ||
            visible.collider != hit.collider || visible.distance > (door ? _doorRay.RaycastDis : RaycastDis)) continue;
        aimIsDoor = door;
        aimHit = visible;
        best = score;
    }
}
