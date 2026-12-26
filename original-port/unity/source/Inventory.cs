// Restored against the shipped Inventory MonoScript. Preserve the scene's .meta GUID.
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;

public class Inventory : MonoBehaviour
{
    private enum DropAction { None, HideOnly, Spawn }
    private enum PickupAction { None, Replace, Equip }

    // List allocation: PC 0x38e900. These are the original serialized references.
    public List<ItemDefs> ItemDefs = new List<ItemDefs>();
    public AudioSource Audio;
    public GameObject ItemsPrefab;

    [DllImport("granny_seed_graph", EntryPoint = "granny_inventory_drop_v1", CallingConvention = CallingConvention.Cdecl)]
    private static extern DropAction PlanDrop(int active, int prefab, int point);
    [DllImport("granny_seed_graph", EntryPoint = "granny_inventory_pickup_v1", CallingConvention = CallingConvention.Cdecl)]
    private static extern PickupAction PlanPickup(int found, int hand);

    // 0x38df50: enumerate every active hand, hide it first, then ask the original
    // plug-in whether to spawn the shared drop prefab at the item's authored pose.
    public void DropLogic()
    {
        foreach (ItemDefs item in ItemDefs)
        {
            if (item == null || !item.handObject || !item.handObject.activeSelf) continue;
            item.handObject.SetActive(false);
            if (PlanDrop(1, ItemsPrefab ? 1 : 0, item.dropPoint ? 1 : 0) == DropAction.Spawn)
            {
                GameObject dropped = Instantiate(ItemsPrefab, item.dropPoint.position, item.dropPoint.rotation);
                dropped.GetComponent<ItemSpawn>().CountItem = item.itemInt;
            }
        }
    }

    public ItemDefs GetItem(string itemName) { return GetItemDefByName(itemName); } // 0x38e490

    public ItemDefs GetItemDefByName(string name) // 0x38e4a0
    {
        for (int i = 0; i < ItemDefs.Count; ++i)
        {
            ItemDefs item = ItemDefs[i];
            if (item != null && item.itemName == name) return item;
        }
        return null;
    }

    public void PickupItem(string itemName) // 0x38e5c0
    {
        ItemDefs item = GetItemDefByName(itemName);
        if (item == null) return;
        DropLogic();
        EquipItem(item);
    }

    internal void EquipItem(ItemDefs item) // 0x38e600
    {
        if (PlanPickup(1, item.handObject ? 1 : 0) == PickupAction.Equip)
            item.handObject.SetActive(true);
        if (Audio && item.pickAudioClip) Audio.PlayOneShot(item.pickAudioClip);
    }
}
