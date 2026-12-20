private static Vector2 PreparePrompt(Image prompt, float scale)
{
    // 0x3ce610: bake the authored x/y scale before applying the screen-size limit.
    if (!prompt) return Vector2.zero;
    RectTransform t = prompt.rectTransform;
    Vector2 size = new Vector2(t.sizeDelta.x * t.localScale.x * scale, t.sizeDelta.y * t.localScale.y * scale);
    t.localScale = Vector3.one;
    t.sizeDelta = size;
    return size;
}

private void LateUpdate()
{
    // 0x3ce8d0. This scales the existing scene Images, no mobile reskin.
    if (!promptCanvas || promptCanvas.scaleFactor <= 0f) return;
    float limit = Mathf.Min(Screen.width, Screen.height) * 0.056f / promptCanvas.scaleFactor;
    if (limit == lastPromptPixelLimit || limit <= 0f) return;
    lastPromptPixelLimit = limit;
    LimitPrompt(EButton_Door, doorPromptSize, limit);
    LimitPrompt(EButton_Pick, pickupPromptSize, limit);
    LimitPrompt(EButtonWinch, winchPromptSize, limit);
}

private static void LimitPrompt(Image prompt, Vector2 original, float limit)
{
    // 0x3cebc0
    float largest = Mathf.Max(original.x, original.y);
    if (prompt && largest > 0f) prompt.rectTransform.sizeDelta = original * Mathf.Min(1f, limit / largest);
}

private static void SetActiveIfChanged(GameObject go, bool active)
{
    // 0x3ced00
    if (go && go.activeSelf != active) go.SetActive(active);
}

private static void SetEnabledIfChanged(Behaviour comp, bool enabled)
{
    // 0x3cee20
    if (comp && comp.enabled != enabled) comp.enabled = enabled;
}

private void ShowRing()
{
    // 0x3cef40. The Android hit target is the separate original PushHand Button.
    WantsRing = true;
    SetActiveIfChanged(Ring, true);
#if UNITY_ANDROID
    SetActiveIfChanged(Button, true);
#endif
}

private void HideRing()
{
    // 0x3cef60: never hide the shared highlight out from under DoorRay.
    WantsRing = false;
#if UNITY_ANDROID
    SetActiveIfChanged(Button, false);
#endif
    if (!_doorRay || !_doorRay.WantsRing) SetActiveIfChanged(Ring, false);
}

private void ShowHighlight(Collider col, string text)
{
    // 0x3cf2d0. Keep the scene's localized typography and original label object.
    SetActiveIfChanged(RotateWinchButton, false);
    SetActiveIfChanged(T_HighlightItem, true);
    if (_highlightTMP && (_lastHighlightCollider != col || _lastHighlightText != text)) {
        _highlightTMP.text = text;
        _lastHighlightCollider = col;
        _lastHighlightText = text;
    }
    ShowRing();
}

public void StopSetOfTexts()
{
    // 0x3d3a60
    if (_needShitTM) _needShitTM.Stop();
}

public void TurnOffItemTexts()
{
    // 0x3d3b50
    SetActiveIfChanged(RotateWinchButton, false);
    SetActiveIfChanged(T_HighlightItem, false);
    _lastHighlightCollider = null;
}

private void ClearInteractionUI()
{
    // 0x3d3be0
    TurnOffItemTexts();
    buttonClicked = false;
    _lastRayCollider = null;
    HideRing();
    SetActiveIfChanged(FuelTankButton, false);
}

private void OnDisable()
{
    // 0x3d08b0
    aimFrame = -1;
    if (pickupHintsChanged) { PlayerPrefs.Save(); pickupHintsChanged = false; }
    ClearInteractionInput();
    if (HP) HP.RotatingWinch = false;
#if UNITY_ANDROID
    SetActiveIfChanged(Button, false);
#endif
}
