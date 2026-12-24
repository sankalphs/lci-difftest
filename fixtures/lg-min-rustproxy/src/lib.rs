pub struct Buf(pub Vec<u8>);

impl Buf {
    // a warning since Rust 1.89 (mismatched_lifetime_syntaxes)
    pub fn iter(&self) -> std::slice::Iter<u8> {
        self.0.iter()
    }
}
