public void OnDestroy()
{
    // 0x3920d0. The original removal notification is on the seed, not the collider.
    WeightController controller = FindObjectOfType<WeightController>();
    if (controller) controller.RemoveItem(this);
}
