internal static bool IsInteraction(Collider collider, string liveName)
{
    // 0x3283a0: component-based fallback targets precede the UTF-16 name lookup.
    if (collider.TryGetComponent<Present>(out _) || collider.TryGetComponent<MonitorSubBasement>(out _)) return true;
    if (string.IsNullOrEmpty(liveName)) return false;
    unsafe { fixed (char* units = liveName) return ClassifyTarget(units, (UIntPtr)liveName.Length) != DoorTarget.None; }
}
