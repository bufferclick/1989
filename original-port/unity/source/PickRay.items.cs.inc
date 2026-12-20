private static uint HeldPiece(GameObject piece, uint flag)
{
    // 0x3cd360: Unity's destroyed-object truthiness matters here too.
    return piece && piece.activeSelf ? flag : 0u;
}

private bool CanActThisFrame(bool jumpscared, bool checkLanding)
{
    // 0x3cd860. Landing is checked for primary interaction, not for dropping.
    bool falling = _playerFH.isFalling;
    bool landing = !falling && checkLanding && _playerFH.isLanding;
    bool jumping = !falling && !landing && WJ.IsJumping;
    return CanAct(falling ? 1 : 0, landing ? 1 : 0, jumping ? 1 : 0, jumpscared ? 1 : 0) == 1;
}

private static EquipmentMode ReadEquipment(bool held, bool paused, bool jumpscared, bool supply, bool busy = false)
{
    // 0x3cd190
    if (!held) return EquipmentMode.Hidden;
    return GetEquipmentMode(1u | (paused ? 2u : 0u) | (jumpscared ? 4u : 0u) | (busy ? 8u : 0u), supply ? 1 : 0);
}

public void CheckItemDropping()
{
    // 0x3cf5f0: special held objects have distinct drop prefabs/poses and do
    // not take the Inventory.DropLogic path. Values are ItemSpawn.CountItem IDs.
    HeldDrop drop = SelectDrop(HeldPiece(H_CR, 1) | HeldPiece(H_DSH, 2) | HeldPiece(H_FT, 4) | HeldPiece(H_PTRAP, 8));
    void SpawnNumber(float number) {
        Instantiate(ItemDrop, DropP.position, DropP.rotation).GetComponent<ItemSpawn>().CountItem = number;
    }
    switch (drop) {
        case HeldDrop.Crossbow:
            H_CR.SetActive(false);
            if (IsCharged) { SpawnNumber(37f); IsCharged = false; DartHasEnergy = false; }
            Drop1.SetActive(false);
            buttonClicked2 = false;
            SpawnNumber(1f);
            break;
        case HeldDrop.DoubleShotgun:
            H_DSH.SetActive(false);
            Drop1.SetActive(false);
            buttonClicked2 = false;
            SpawnNumber(30f);
            ShotgunHandMain.localPosition = ShotgunHandMain_ZeroPos;
            ShotgunHandMain.localEulerAngles = ShotgunHandMain_ZeroRot;
            var e = ShotgunHandPipes.localEulerAngles;
            ShotgunHandPipes.localEulerAngles = new Vector3(9.6f, e.y, e.z);
            break;
        case HeldDrop.FreezeTrap:
        case HeldDrop.PoisonTrap:
            bool freeze = drop == HeldDrop.FreezeTrap;
            (freeze ? H_FT : H_PTRAP).SetActive(false);
            Drop1.SetActive(false);
            buttonClicked2 = false;
            Instantiate(freeze ? O_FT : O_PTRAP, DropPFreezeTrap.position, DropPFreezeTrap.rotation)
                .GetComponent<Rigidbody>().AddForce(Vector3.down * DropForceItem, ForceMode.Impulse);
            break;
        default:
            Drop1.SetActive(false);
            buttonClicked2 = false;
            Inventory.DropLogic();
            break;
    }
}

public void PickShotgun()
{
    // 0x3d0ee0
    MoreAmmo1.SetActive(true);
    if (!_sgAnim && H_SG) _sgAnim = H_SG.GetComponentInChildren<Animation>();
    _audioSource.PlayOneShot(LoadedGun ? LoadPrepareGun : LoadGun);
    _sgAnim.Play(LoadedGun ? "Load" : "OpenEmpty");
}

private void Update()
{
    // PORT SCOPE: the item/hand path within 0x3d7520. The weapon, puzzle,
    // fuel, hint and escape switches are not reconstructed by this method yet.
    // Never substitute a generic pickup/use for an unknown authored interaction.
    HP.RotatingWinch = false;
    bool scared = PlayerStatus.IsJumpscared;
    if (Paused.IsPaused || scared) ClearInteractionInput();
    else {
        buttonClicked = false;
        if (Input.GetKeyDown(DropKey)) HandleButtonClick1();
    }
    if (Paused.IsPaused) return;
    bool hud = !_playerFH.isLanding && !WJ.IsJumping && !scared;
    SetEnabledIfChanged(Space, hud);
    SetEnabledIfChanged(Shoot1, hud);
    SetEnabledIfChanged(Shoot2, hud);
    SetEnabledIfChanged(Shoot3, hud);
    SetEnabledIfChanged(SprayShoot, hud);
    SetEnabledIfChanged(Use, hud);
    SetEnabledIfChanged(_ammoImg2, hud);
    SetEnabledIfChanged(_ammoImg1, hud);
    SetEnabledIfChanged(Crosshair, !(EButton_Door.gameObject.activeSelf || EButton_Pick.gameObject.activeSelf || EButtonWinch.gameObject.activeSelf));

    Vector3 origin = transform.position, forward = transform.forward;
    bool near = Physics.Raycast(origin, forward, out RaycastHit obstruction, RaycastCheckItemDis, GunLayers);
    bool grid = near && ReadTarget(TargetDomain.Grid, obstruction.collider.gameObject.name) == Target.HoleGrid;
    CanDropDis = !near || grid;
    bool closeGrid = Physics.Raycast(origin, forward, out RaycastHit close, 0.6f) &&
        (close.collider == obstruction.collider ? grid : ReadTarget(TargetDomain.Grid, close.collider.gameObject.name) == Target.HoleGrid);
    DropP.position = (closeGrid ? DropPointGridsPos : DropPointNormalPos).position;
    if (buttonClicked2 && Drop1.activeSelf && CanDropDis && CanActThisFrame(scared, false)) CheckItemDropping();
    buttonClicked2 = false;

    Collider target = null;
    RaycastHit hit = default;
    bool ready = false;
    if (!scared && TryInteractionHit(false, out hit) &&
        !(hit.collider.TryGetComponent<AnimatedStuff>(out var busy) && busy.IsInteractionBusy)) {
        target = hit.collider;
        ready = CanActThisFrame(false, true);
    }
    buttonClicked = press.Read(target, MainInteract, ready);
    if (!ready) { ClearInteractionUI(); HP.FillingTank = false; return; }
    bool down = buttonClicked;
    if (_lastRayCollider != target) {
        _lastRayCollider = target;
        _hoveredAudio = null;
        _hoveredItem = null;
        target.TryGetComponent(out _hoveredDoor);
        _lastTarget = ReadTarget(TargetDomain.Scene, _hoveredDoor ? _hoveredDoor.InteractionName : target.gameObject.name);
    } else if (down || _hoveredDoor) {
        _lastTarget = ReadTarget(TargetDomain.Scene, _hoveredDoor ? _hoveredDoor.InteractionName : target.gameObject.name);
    }
    // Only the seeded-item default arm is implemented here. Do not destroy
    // a named puzzle object as if it were an unknown loose item.
    if (_lastTarget != Target.None) { ClearInteractionUI(); return; }
    if (!_hoveredItem) target.TryGetComponent(out _hoveredItem);
    ItemSeedData seed = _hoveredItem;
    if (!seed && !target.isTrigger && hit.rigidbody) hit.rigidbody.TryGetComponent(out seed);
    if (!seed) { ClearInteractionUI(); return; }
    Target kind = ReadPickupItem(seed.itemName);
    bool cross = kind == Target.ItemCrossbow, freeze = kind == Target.ItemFreezeTrap, poison = kind == Target.ItemPoisonTrap;
    ItemDefs item = null;
    if (!cross && !freeze && !poison) {
        item = Inventory.GetItemDefByName(seed.itemName);
        if (item == null) { ClearInteractionUI(); return; }
    }
    ShowHighlight(target, cross ? "Crossbow" : freeze ? "Freeze trap" : poison ? "Poison trap" : item.textHighlighted);
    if (down) {
        buttonClicked = false;
        CheckItemDropping();
        if (item != null) { Inventory.EquipItem(item); if (kind == Target.ItemRegShotgun) PickShotgun(); }
        Destroy(seed.gameObject);
        TurnOffItemTexts();
        if (cross || freeze || poison) (cross ? H_CR : freeze ? H_FT : H_PTRAP).SetActive(true);
        Drop1.SetActive(true);
        HideRing();
        if (cross || freeze || poison) _audioSource.PlayOneShot(cross ? PickCross : PickUp);
        _lastRayCollider = null;
    }
    SetActiveIfChanged(RotateWinchButton, false);
    SetActiveIfChanged(FuelTankButton, false);
}
