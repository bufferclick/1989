	internal struct InteractionPress
	{
		private Collider pending;
		private float expires;

		// Android-only input edge. Instance-local: a door must not consume a pickup
		// touch. The next-frame allowance handles EventSystem.Update running after
		// the ray's Update. A hold is never polled as a new press.
		private bool touchQueued;
		private int touchFrame;
		internal void TouchDown()
		{
			touchFrame = Time.frameCount;
			touchQueued = true;
		}

		// PC 0x3dd670. The 120 ms is an expiry for an already-targeted input
		// while not ready; it is NOT a wait before accepting a ready target.
		internal bool Read(Collider target, KeyCode key, bool ready)
		{
			bool down = touchQueued && unchecked((uint)(Time.frameCount - touchFrame)) <= 1u;
			touchQueued = false;
			if (!target || target != pending || !(Time.unscaledTime <= expires)) pending = null;
			if (target && (Input.GetKeyDown(key) || down))
			{
				pending = target;
				expires = Time.unscaledTime + 0.12f;
			}
			if (!ready || !pending) return false;
			pending = null;
			return true;
		}
	}
