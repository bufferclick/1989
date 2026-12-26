//! Count *completed* frame submissions, not VSYNC callbacks or simulation steps.
use std::time::{Duration, Instant};
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reading {
    Idle,
    Sampling,
    Fps(u32),
}
#[derive(Default)]
pub struct FrameMeter {
    window: Option<Instant>,
    intervals: u32,
    value: Option<u32>,
}
impl FrameMeter {
    pub fn reset(&mut self) {
        *self = Self::default()
    }
    pub fn reading(&self, animated: bool) -> Reading {
        if !animated {
            Reading::Idle
        } else {
            self.value.map_or(Reading::Sampling, Reading::Fps)
        }
    }
    pub fn presented(&mut self, now: Instant) {
        let Some(start) = self.window else {
            self.window = Some(now);
            return;
        };
        self.intervals += 1;
        let span = now.duration_since(start);
        if span >= Duration::from_millis(500) {
            self.value = Some((f64::from(self.intervals) / span.as_secs_f64()).round() as u32);
            self.window = Some(now);
            self.intervals = 0;
        }
    }
}
/// A cap is an upper bound on continuous animation, not an input debounce.
/// Advance the deadline on the target clock rather than rounding to whole vsyncs.
#[derive(Default)]
pub struct FrameCap {
    next: Option<Instant>,
    hz: u32,
}
impl FrameCap {
    pub fn due(&mut self, now: Instant, hz: u32) -> bool {
        if hz == 0 {
            *self = Self::default();
            return true;
        }
        let period = Duration::from_secs_f64(1. / f64::from(hz));
        let next = if self.hz == hz {
            self.next.unwrap_or(now)
        } else {
            now
        };
        self.hz = hz;
        if now + Duration::from_micros(300) < next {
            return false;
        }
        self.next = Some(if now.saturating_duration_since(next) >= period {
            now + period
        } else {
            next + period
        });
        true
    }
}
