//! Small text codecs.
#![cfg_attr(not(feature = "std"), no_std)]
extern crate alloc;
use alloc::string::String;

/// Run-length encoding.
///
/// ```
/// assert_eq!(codec::rle("aaab"), "3a1b");
/// ```
pub fn rle(s: &str) -> String {
    let mut out = String::new();
    let mut it = s.chars().peekable();
    while let Some(c) = it.next() {
        let mut n = 1;
        while it.next_if_eq(&c).is_some() {
            n += 1;
        }
        push_num(&mut out, n);
        out.push(c);
    }
    out
}

fn push_num(out: &mut String, n: u32) {
    if n >= 10 {
        push_num(out, n / 10);
    }
    out.push((b'0' + (n % 10) as u8) as char);
}

#[cfg(feature = "hex")]
/// Hex encoding.
pub fn hex(b: &[u8]) -> String {
    let d = b"0123456789abcdef";
    b.iter().flat_map(|x| [d[(x >> 4) as usize] as char, d[(x & 15) as usize] as char]).collect()
}

#[cfg(feature = "url")]
/// Percent encoding.
pub fn url(s: &str) -> std::string::String {
    s.bytes().map(|b| if b.is_ascii_alphanumeric() { (b as char).to_string() } else { format!("%{b:02X}") }).collect()
}

#[cfg(feature = "broken")]
pub fn broken() -> u8 {
    300u16
}

/// Planted overflow: panics in debug, wraps in release.
pub fn checksum(b: &[u8]) -> u8 {
    let mut s = 0u8;
    for x in b {
        s += x;
    }
    s
}

pub fn dialect() -> &'static str {
    env!("CODEC_DIALECT")
}
