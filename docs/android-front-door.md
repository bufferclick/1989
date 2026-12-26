# Play the front-door route in the Rust prototype

This walkthrough is for the separate Rust implementation, not an Android build of the original Windows game code.

Use the [signed format-7 gameplay candidate](https://github.com/bufferclick/captest/actions/runs/50550351923/artifacts/17334419079), not the public `mobile-1.2.0` menu release. The Actions download is a ZIP; the installable file inside is `RustLegacy1.4.0-dev.apk`. This build is 34,053,375 bytes; its SHA-256 is `69fa883ea69924cfba5ef7ae5dcb6a9bef30bb7de2a944d19852c01876f09cdd`. Preview builds can have different signers. If Android requires an uninstall, that deletes the old build’s private profile.

From **Play**, choose **Normal**, item preset **4**, **Extras off**, **Extra Locks off**, and **Granny off**. Continue through Game Tips into the house. **Save & test** in the control editor is not the house. Hold the movement pad to walk, swipe an empty area to look, and aim the center dot at an object before tapping **Interact**. Picking up another tool drops the one you were holding.

<details>
<summary>Day 1 walkthrough (puzzle spoilers)</summary>

1. Go down to the garage for the **cutting pliers**. Cut the front-door wire, then open the fuse-box cover and cut the basement wire. Return to the car, release the **passenger door**, open the **glove compartment**, and take the cabinet key.
2. Unlock the cabinet and pick up the crossbow and a dart. From a clear view through the old-house opening, aim at the target plate and tap **Use item**. Go back to the steel door and open it: hitting the plate releases the latch, not the door itself. Take the **hammer** and use it twice on the front-door plank.
3. Retrieve the crossbow, load another dart, and use it on the screwdriver tin. Pick up the **screwdriver** where it lands. Take both screws out of the rusty cover, retrieve the **padlock key**, and unlock the front-door padlock. Find the **code** by the old cellar stairs and use it on the front-door code lock.
4. Open the secret panel to reach the **book**. Use the bookshelf switch, place the book on its stand, and walk to the front hall to trigger the book-room event. Give the animation time to finish, then return for the **spider key** and use it on the cellar hatch.
5. Open the **kitchen microwave** for the wheel crank. Fit it at the cellar grille. Bring the screwdriver to the vent cover, remove all four screws, and take the **master key** to the front door.

</details>

[Signed Android replay](https://github.com/bufferclick/captest/actions/runs/50553814092) · [checkpoint screenshots and frame log](https://github.com/bufferclick/captest/actions/runs/50553814092/artifacts/17336987367). The check started with cleared app data and required the actual `Escaped` state on Day 1 with the master key and all four required lock bits. This is one preset and one ending on an API 34 emulator; other presets move the items.
