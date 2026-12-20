private void Update()
{
    // 0x393960 selects a CHILD of this instance of the shipped drop prefab.
    // Switch offsets, not declaration order: note shotgun2 and both ornaments.
    if (Spawned) return;
    GameObject child = GetItemSlot(new SpawnInput { CountItem = CountItem }) switch
    {
        1 => crossbow,
        2 => plier,
        3 => battery,
        4 => gas,
        5 => seed,
        6 => book,
        7 => winch,
        8 => carbattery,
        9 => carkey,
        10 => cutter,
        11 => code,
        12 => baton,
        13 => eckey,
        14 => hammer,
        15 => padlock,
        16 => mas,
        17 => kugg1,
        18 => kugg2,
        19 => meat,
        20 => melon,
        21 => spray,
        22 => plank,
        23 => playh,
        24 => remote,
        25 => data,
        26 => rusty,
        27 => safe,
        28 => screw,
        29 => shotgun,
        30 => shotgun2,
        31 => sp1,
        32 => sp2,
        33 => sp3,
        34 => spark,
        35 => special,
        36 => spider,
        37 => syringe,
        38 => t1,
        39 => t2,
        40 => t3,
        41 => t4,
        42 => teddy,
        43 => text,
        44 => topp,
        45 => wp,
        46 => vas,
        47 => vas2,
        48 => vas3,
        49 => wheel,
        50 => stick,
        51 => wrench,
        52 => rat,
        53 => ornamentfreeze,
        54 => ornamentbomb,
        55 => fuse,
        _ => null,
    };
    // The shipped default/null branch does not substitute an unrelated object.
    child.SetActive(true);
    if (child == safe) child.AddComponent<SafeKeyResting>();
    var body = child.GetComponent<Rigidbody>();
    Vector3 impulse = GetDropImpulse(new DropInput { Forward = child.transform.forward, Force = DropForceItem });
    body.AddForce(impulse, ForceMode.Impulse);
    child.transform.parent = null;
    Spawned = true;
    Destroy(gameObject);
}
