//! Read only the checked-in atlas/pose a draw uses. Raw asset buffers stay
//! borrowed until upload; compressed pages are decoded at most once per device.
use android_activity::{ndk::asset::AssetManager, AndroidApp};
use std::ffi::CString;
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Format {
    Rgb,
    Rgba,
    La,
    Etc1,
}
pub struct Image<'a> {
    pub w: u32,
    pub h: u32,
    pub format: Format,
    pub bytes: &'a [u8],
}

pub fn load<T>(
    app: &AndroidApp,
    key: &str,
    upload: impl FnOnce(Image<'_>) -> Result<T, String>,
) -> Result<T, String> {
    read(&app.asset_manager(), key, upload)
}
pub fn read<T>(
    am: &AssetManager,
    key: &str,
    upload: impl FnOnce(Image<'_>) -> Result<T, String>,
) -> Result<T, String> {
    if key.is_empty() {
        return upload(Image {
            w: 1,
            h: 1,
            format: Format::Rgba,
            bytes: &[255; 4],
        });
    }
    let cam = key.strip_prefix("cam-");
    let pose = key.starts_with("pose-");
    let glyph = ["regular-", "bold-", "oswald-", "cjk-"]
        .iter()
        .any(|p| key.starts_with(p));
    let raw = key == "cam-hall"
        || ["home-", "bold-", "regular-"]
            .iter()
            .any(|p| key.starts_with(p));
    let path = if key == "cam-hall" {
        "native/idle/hall.rtex".into()
    } else if let Some(c) = cam {
        format!("native/camera/{c}.jpg")
    } else if pose {
        format!("native/idle/{key}.pkm")
    } else {
        format!(
            "native/pages/{key}.{}",
            if raw {
                "rtex"
            } else if glyph {
                "png"
            } else {
                "webp"
            }
        )
    };
    let mut file = am
        .open(&CString::new(path.as_str()).unwrap())
        .ok_or_else(|| format!("Missing texture {path}"))?;
    let b = file.buffer().map_err(|e| e.to_string())?;
    if raw {
        if b.len() < 9 || &b[..4] != b"RTX1" {
            return Err(path);
        }
        let w = u16::from_le_bytes([b[4], b[5]]) as u32;
        let h = u16::from_le_bytes([b[6], b[7]]) as u32;
        let format = match b[8] {
            2 => Format::La,
            3 => Format::Rgb,
            4 => Format::Rgba,
            _ => return Err(path),
        };
        if w == 0 || h == 0 || u64::from(w) * u64::from(h) * u64::from(b[8]) != (b.len() - 9) as u64
        {
            return Err(path);
        }
        upload(Image {
            w,
            h,
            format,
            bytes: &b[9..],
        })
    } else if pose {
        if b.len() < 16 || &b[..8] != b"PKM 10\0\0" {
            return Err(path);
        }
        let w = u16::from_be_bytes([b[12], b[13]]) as u32;
        let h = u16::from_be_bytes([b[14], b[15]]) as u32;
        if w == 0
            || h == 0
            || w % 4 != 0
            || h % 4 != 0
            || u64::from(w) * u64::from(h) / 2 != (b.len() - 16) as u64
        {
            return Err(path);
        }
        upload(Image {
            w,
            h,
            format: Format::Etc1,
            bytes: &b[16..],
        })
    } else {
        let img = image::load_from_memory(b).map_err(|e| format!("{path}: {e}"))?;
        let (w, h) = (img.width(), img.height());
        let (format, pixels) = if glyph {
            (
                Format::La,
                img.into_luma8()
                    .into_raw()
                    .into_iter()
                    .flat_map(|a| [255, a])
                    .collect(),
            )
        } else if cam.is_some() {
            (Format::Rgb, img.into_rgb8().into_raw())
        } else {
            (Format::Rgba, img.into_rgba8().into_raw())
        };
        upload(Image {
            w,
            h,
            format,
            bytes: &pixels,
        })
    }
}
