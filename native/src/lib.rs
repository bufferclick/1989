//! All application code shipped in the Android APK lives in this crate.
#[cfg(target_os = "android")]
mod android;
pub mod board;
pub mod controls;
pub mod controls_view;
pub mod draw;
pub mod house;
pub mod idle;
pub mod layout;
pub mod locale;
pub mod menu;
pub mod pacing;
pub mod paint;
pub mod pc_rules;
pub mod profile;
pub mod scene;
pub mod touch;
pub mod ui;

#[cfg(test)]
mod tests;
