private bool IsPlayingDoorClip(AnimationClip clip)
{
    // 0x2b96a0: an animation whose timeline has already finished isn't busy.
    return AnimatedObject && clip && AnimatedObject.IsPlaying(clip.name) && AnimatedObject[clip.name].normalizedTime < 1f;
}
