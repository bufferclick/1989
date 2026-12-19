# Attic: what the port uses, and what is still separate

The input is the repository’s PC v1.0.3 release. Component IDs, GameObject IDs and inventory IDs are different namespaces. In particular, the nails on the **front door** and the three tall boards in the **attic doorway** do not share a gameplay counter.

## Implemented in format 7

- `PickRay.Update` uses `PickRay.Target.PlankAttic` / `PlankaOH` (9 / 10). The interaction tests the active hammer hand, `H_HA` (field offset `0x268`); without it the PC text is “I need a hammer”. With it the game calls `PlankFall.BreakPlank` on the hit collider. See the recovered bodies and their literal map in `gameplay/`.
- The attic boards are GOs `144`, `1328` and `1287`; `736`, `844` and `902` are the old-house boards. Each starts with a kinematic, gravity-enabled Rigidbody, a box and a capsule. Breaking a board releases that **particular instance**, plays sharedassets1 clip `1978`, and makes it an Item-layer pickup. It does not equip it on the same press. In the port, the loose-body solver handles its translation and contacts; it is not a complete PhysX angular simulation.
- The pickup is inventory **Plank (22)**, hand mesh GO `961`, drop point transform `10158`. The world meshes retain their individual IDs. A dropped board uses the position and rotation of the authored drop point relative to the moving camera, not its original nailed pose.
- The Normal/preset-5 signed test fetches the winch from the closet, fits it at the well, retrieves the hammer, opens the attic doorway, and takes the pliers from drawer `811`. It ends with both circuits cut; it is not an escape test. The touchscreen fixture approaches the doorway on the solid floor away from trigger `525`.

## Do not infer these transitions from the board pickup

| System | PC evidence for the next porting step |
|---|---|
| Fragile floor and bridge | `TriggerBrokeFloor` on GO `525` references floor pieces `515`, `19`, `1203`, `158` and separate support collider `7700`. `BreakPlanks` disables the support and releases the four pieces. `HandlePuzzles.PlacePlank` also calls it, disables the placement trigger/highlight (`1186` / `2962`) and enables the authored bridge `856`. Removing a nailed wall board alone is **not** placing that bridge. |
| Prison and fan | `PrisonCaptureTrigger` on `1073` references the prison door `251`; pins `249` and `512` have `SprintRemovesItself`. The serialized trigger starts with `Locked=0`, `Sprints=0`. Door clips `1703`–`1705` and pin clip `1722` are in `art/pc/level1/interior.json`. Preset 5’s wheel crank is by the fan (`1001`, cable `1250`), **not** in drawer `811`. |
| Other attic doors | `InnerdoorVind` (`8930`, `AtticDoorManage`) and `AtticSpiderDoor` (`1312`) are separate objects from the prison door, the nailed entrance and the spider-cellar hatch. Registering a door’s clips does not make that door traversable in the port. |

Keep the original collision and pickup distances when verifying these systems. A route that merely reaches the same X/Z coordinate on the storey below does not demonstrate access.
