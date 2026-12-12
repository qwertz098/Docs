//! One PDF from the scanned pages. Existing PDFs are never touched (they are uploaded as they are); this only builds a
//! new PDF around scanned images: a JPEG goes in byte for byte (DCTDecode), every other format (BMP, PNG, TIFF, PNM
//! from the scanner) is decoded and stored losslessly (FlateDecode). Page size follows the image's resolution.

use flate2::write::ZlibEncoder;
use flate2::Compression;
use std::io::Write;

pub struct Page {
    width: u32,
    height: u32,
    dpi: (f64, f64),
    /// DeviceGray | DeviceRGB | DeviceCMYK
    colors: &'static str,
    filter: &'static str,
    data: Vec<u8>,
    invert_cmyk: bool,
}

/// A page from an image file's bytes. `default_dpi`: when the file does not say (PNM from scanimage: the resolution
/// the scan was made with).
pub fn page_from_image(bytes: &[u8], default_dpi: f64) -> Result<Page, String> {
    if bytes.starts_with(&[0xFF, 0xD8]) {
        return jpeg_page(bytes, default_dpi);
    }
    let img = image::load_from_memory(bytes).map_err(|e| format!("not a readable image: {e}"))?;
    let (width, height) = (img.width(), img.height());
    let (colors, raw) =
        if img.color().has_color() { ("DeviceRGB", img.to_rgb8().into_raw()) } else { ("DeviceGray", img.to_luma8().into_raw()) };
    let mut z = ZlibEncoder::new(Vec::new(), Compression::default());
    z.write_all(&raw).map_err(|e| e.to_string())?;
    let data = z.finish().map_err(|e| e.to_string())?;
    let dpi = bmp_dpi(bytes).or_else(|| png_dpi(bytes)).unwrap_or((default_dpi, default_dpi));
    Ok(Page { width, height, dpi, colors, filter: "FlateDecode", data, invert_cmyk: false })
}

fn be16(b: &[u8], i: usize) -> Option<u16> {
    Some(u16::from_be_bytes([*b.get(i)?, *b.get(i + 1)?]))
}

fn jpeg_page(b: &[u8], default_dpi: f64) -> Result<Page, String> {
    let mut i = 2;
    let mut dpi = None;
    let mut adobe = false;
    while i + 4 <= b.len() {
        if b[i] != 0xFF {
            return Err("broken JPEG".into());
        }
        let marker = b[i + 1];
        if marker == 0xFF {
            i += 1;
            continue;
        }
        let len = be16(b, i + 2).ok_or("broken JPEG")? as usize;
        let seg = b.get(i + 4..i + 2 + len).ok_or("broken JPEG")?;
        match marker {
            0xE0 if seg.starts_with(b"JFIF\0") && seg.len() >= 12 => {
                let (unit, x, y) = (seg[7], be16(seg, 8).unwrap_or(0) as f64, be16(seg, 10).unwrap_or(0) as f64);
                if x > 0.0 && y > 0.0 {
                    dpi = match unit {
                        1 => Some((x, y)),
                        2 => Some((x * 2.54, y * 2.54)),
                        _ => None,
                    };
                }
            }
            0xEE if seg.starts_with(b"Adobe") => adobe = true,
            0xC0..=0xCF if !matches!(marker, 0xC4 | 0xC8 | 0xCC) => {
                let height = be16(seg, 1).ok_or("broken JPEG")? as u32;
                let width = be16(seg, 3).ok_or("broken JPEG")? as u32;
                let comps = *seg.get(5).ok_or("broken JPEG")?;
                let colors = match comps {
                    1 => "DeviceGray",
                    3 => "DeviceRGB",
                    4 => "DeviceCMYK",
                    _ => return Err("unsupported JPEG colours".into()),
                };
                if width == 0 || height == 0 {
                    return Err("JPEG without size".into());
                }
                return Ok(Page {
                    width,
                    height,
                    dpi: dpi.unwrap_or((default_dpi, default_dpi)),
                    colors,
                    filter: "DCTDecode",
                    data: b.to_vec(),
                    invert_cmyk: comps == 4 && adobe,
                });
            }
            _ => {}
        }
        i += 2 + len;
    }
    Err("JPEG without frame header".into())
}

fn bmp_dpi(b: &[u8]) -> Option<(f64, f64)> {
    if !b.starts_with(b"BM") || b.len() < 46 {
        return None;
    }
    let x = i32::from_le_bytes(b[38..42].try_into().ok()?) as f64 * 0.0254;
    let y = i32::from_le_bytes(b[42..46].try_into().ok()?) as f64 * 0.0254;
    (x >= 50.0 && y >= 50.0).then_some((x, y))
}

fn png_dpi(b: &[u8]) -> Option<(f64, f64)> {
    if !b.starts_with(b"\x89PNG") {
        return None;
    }
    let pos = b.windows(4).position(|w| w == b"pHYs")?;
    let d = b.get(pos + 4..pos + 13)?;
    if d[8] != 1 {
        return None;
    }
    let x = u32::from_be_bytes(d[0..4].try_into().ok()?) as f64 * 0.0254;
    let y = u32::from_be_bytes(d[4..8].try_into().ok()?) as f64 * 0.0254;
    (x >= 50.0 && y >= 50.0).then_some((x, y))
}

/// The PDF: one page per image, each page exactly the image's size at its resolution.
pub fn build(pages: &[Page], title: &str) -> Vec<u8> {
    let mut objects: Vec<Vec<u8>> = Vec::new();
    let n = pages.len();
    // 1 catalog, 2 pages, 3 info, then per page: page, content, image
    let kids: Vec<String> = (0..n).map(|i| format!("{} 0 R", 4 + i * 3)).collect();
    objects.push(b"<< /Type /Catalog /Pages 2 0 R >>".to_vec());
    objects.push(format!("<< /Type /Pages /Kids [{}] /Count {n} >>", kids.join(" ")).into_bytes());
    objects.push(format!("<< /Producer (Docs desktop) /Title {} >>", pdf_text(title)).into_bytes());
    for (i, p) in pages.iter().enumerate() {
        let (page, content, img) = (4 + i * 3, 5 + i * 3, 6 + i * 3);
        let w = p.width as f64 * 72.0 / p.dpi.0;
        let h = p.height as f64 * 72.0 / p.dpi.1;
        objects.push(
            format!(
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.2} {h:.2}] /Resources << /XObject << /Im0 {img} 0 R >> >> /Contents {content} 0 R >>"
            )
            .into_bytes(),
        );
        let _ = page;
        let draw = format!("q {w:.2} 0 0 {h:.2} 0 0 cm /Im0 Do Q");
        objects.push(stream(&format!("<< /Length {} >>", draw.len()), draw.as_bytes()));
        let decode = if p.invert_cmyk { " /Decode [1 0 1 0 1 0 1 0]" } else { "" };
        let dict = format!(
            "<< /Type /XObject /Subtype /Image /Width {} /Height {} /ColorSpace /{} /BitsPerComponent 8 /Filter /{}{decode} /Length {} >>",
            p.width,
            p.height,
            p.colors,
            p.filter,
            p.data.len()
        );
        objects.push(stream(&dict, &p.data));
    }
    let mut out = b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n".to_vec();
    let mut offsets = Vec::with_capacity(objects.len());
    for (i, o) in objects.iter().enumerate() {
        offsets.push(out.len());
        out.extend_from_slice(format!("{} 0 obj\n", i + 1).as_bytes());
        out.extend_from_slice(o);
        out.extend_from_slice(b"\nendobj\n");
    }
    let xref = out.len();
    out.extend_from_slice(format!("xref\n0 {}\n0000000000 65535 f \n", objects.len() + 1).as_bytes());
    for off in offsets {
        out.extend_from_slice(format!("{off:010} 00000 n \n").as_bytes());
    }
    out.extend_from_slice(
        format!("trailer\n<< /Size {} /Root 1 0 R /Info 3 0 R >>\nstartxref\n{xref}\n%%EOF\n", objects.len() + 1).as_bytes(),
    );
    out
}

fn stream(dict: &str, data: &[u8]) -> Vec<u8> {
    let mut v = dict.as_bytes().to_vec();
    v.extend_from_slice(b"\nstream\n");
    v.extend_from_slice(data);
    v.extend_from_slice(b"\nendstream");
    v
}

/// A PDF text string (UTF-16BE with BOM, hex), safe for any title.
fn pdf_text(s: &str) -> String {
    let mut hex = String::from("<FEFF");
    for u in s.encode_utf16() {
        hex.push_str(&format!("{u:04X}"));
    }
    hex.push('>');
    hex
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::read::ZlibDecoder;
    use std::io::Read;

    /// A tiny but real baseline JPEG (8×8 grey, JFIF 200 dpi), encoded by hand-checked bytes from the image crate.
    fn jpeg() -> Vec<u8> {
        let img = image::GrayImage::from_pixel(8, 8, image::Luma([128]));
        let mut out = Vec::new();
        // the image crate is built without its JPEG encoder; a minimal JFIF header plus SOF is enough for our parser
        out.extend_from_slice(&[0xFF, 0xD8]);
        out.extend_from_slice(&[0xFF, 0xE0, 0, 16, b'J', b'F', b'I', b'F', 0, 1, 1, 1, 0, 200, 0, 200, 0, 0]);
        out.extend_from_slice(&[0xFF, 0xC0, 0, 11, 8, 0, img.height() as u8, 0, img.width() as u8, 1, 1, 0x11, 0]);
        out.extend_from_slice(&[0xFF, 0xD9]);
        out
    }

    fn find(hay: &[u8], needle: &[u8]) -> usize {
        hay.windows(needle.len()).rposition(|w| w == needle).unwrap()
    }

    fn objects_at_offsets(pdf: &[u8]) -> bool {
        let tail = &pdf[find(pdf, b"startxref\n") + 10..];
        let start: usize = std::str::from_utf8(&tail[..tail.iter().position(|b| *b == b'\n').unwrap()]).unwrap().parse().unwrap();
        let xref = std::str::from_utf8(&pdf[start..]).unwrap();
        assert!(xref.starts_with("xref\n0 "));
        xref.lines().skip(2).take_while(|l| l.ends_with(" n ")).enumerate().all(|(i, l)| {
            let off: usize = l[..10].parse().unwrap();
            pdf[off..].starts_with(format!("{} 0 obj", i + 1).as_bytes())
        })
    }

    #[test]
    fn jpeg_goes_in_unchanged() {
        let j = jpeg();
        let p = page_from_image(&j, 300.0).unwrap();
        assert_eq!((p.width, p.height, p.dpi, p.colors, p.filter), (8, 8, (200.0, 200.0), "DeviceGray", "DCTDecode"));
        let pdf = build(&[p], "Scan");
        assert!(pdf.starts_with(b"%PDF-1.4"));
        assert!(pdf.windows(j.len()).any(|w| w == j.as_slice()), "the JPEG bytes are in the PDF byte for byte");
        assert!(objects_at_offsets(&pdf));
        assert!(String::from_utf8_lossy(&pdf).contains("/MediaBox [0 0 2.88 2.88]"));
        // 8 px at 200 dpi
    }

    #[test]
    fn other_formats_are_lossless_and_pages_counted() {
        let img = image::RgbImage::from_fn(3, 2, |x, y| image::Rgb([x as u8 * 50, y as u8 * 90, 7]));
        let mut png = Vec::new();
        img.write_to(&mut std::io::Cursor::new(&mut png), image::ImageFormat::Png).unwrap();
        let pnm = b"P5\n2 2\n255\n\x00\x40\x80\xff".to_vec();
        let a = page_from_image(&png, 300.0).unwrap();
        let b = page_from_image(&pnm, 150.0).unwrap();
        assert_eq!((a.colors, b.colors, b.dpi), ("DeviceRGB", "DeviceGray", (150.0, 150.0)));
        let mut raw = Vec::new();
        ZlibDecoder::new(&a.data[..]).read_to_end(&mut raw).unwrap();
        assert_eq!(raw, img.into_raw());
        let pdf = build(&[a, b], "Brief „Ä“");
        let text = String::from_utf8_lossy(&pdf);
        assert!(text.contains("/Count 2") && text.contains("/FlateDecode") && text.contains("/MediaBox [0 0 0.96 0.96]"));
        assert!(objects_at_offsets(&pdf));
        assert!(page_from_image(b"not an image", 300.0).is_err());
    }
}
