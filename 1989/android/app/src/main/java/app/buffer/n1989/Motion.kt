package app.buffer.n1989

import android.animation.AnimatorSet
import android.animation.ObjectAnimator
import android.animation.StateListAnimator
import android.animation.ValueAnimator
import android.transition.Fade
import android.transition.TransitionManager
import android.view.View
import android.view.ViewGroup
import android.view.animation.PathInterpolator

/** Motion is attached to state changes, never a timer on the screen. No animation when Android motion is off. */
internal object Motion {
    val ease = PathInterpolator(.19f, 1f, .22f, 1f)
    val settle = PathInterpolator(.23f, .9f, .3f, 1f)
    fun allowed() = ValueAnimator.areAnimatorsEnabled()

    // A StateListAnimator also handles keyboard/remote interaction without replacing accessibility clicks.
    fun press(view: View) {
        if (!allowed()) { view.stateListAnimator=null; view.scaleX=1f;view.scaleY=1f; return }
        fun scale(n: Float, ms: Long) = AnimatorSet().apply {
            playTogether(ObjectAnimator.ofFloat(view, View.SCALE_X, n), ObjectAnimator.ofFloat(view, View.SCALE_Y, n))
            duration=ms;interpolator=settle
        }
        view.stateListAnimator = StateListAnimator().apply {
            addState(intArrayOf(android.R.attr.state_enabled,android.R.attr.state_pressed),scale(.977f,85))
            addState(intArrayOf(),scale(1f,180))
        }
    }

    fun pageOut(parent: ViewGroup, old: View?) {
        TransitionManager.endTransitions(parent)
        if (!allowed() || old==null || !old.isLaidOut) return
        val f=Fade(Fade.OUT).apply {addTarget(old);duration=150;interpolator=settle}
        TransitionManager.beginDelayedTransition(parent,f)
    }

    fun enter(view: View, distance: Float, delay: Long=0, horizontal: Boolean=false) {
        if (!allowed()) return
        view.alpha=0f
        if(horizontal)view.translationX=distance else view.translationY=distance
        view.animate().alpha(1f).translationX(0f).translationY(0f).setInterpolator(ease)
            .setDuration(330).setStartDelay(delay).withEndAction {view.animate().startDelay=0}.start()
    }

    /** Layout-first FLIP: move an existing view from its previous on-screen position to its new slot. */
    fun fromPreviousPosition(view: View, delta: Int) {
        if(!allowed() || delta==0)return
        view.animate().cancel();view.translationY=delta.toFloat()
        view.animate().translationY(0f).setStartDelay(0).setDuration(300).setInterpolator(ease).start()
    }

    fun hideRemoved(parent: ViewGroup, removed: List<View>) {
        TransitionManager.endTransitions(parent)
        if(!allowed() || removed.isEmpty() || !parent.isLaidOut)return
        TransitionManager.beginDelayedTransition(parent,Fade(Fade.OUT).apply {
            removed.forEach {addTarget(it)};duration=170;interpolator=settle
        })
    }
}
