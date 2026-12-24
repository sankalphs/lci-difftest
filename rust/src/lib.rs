pub fn upper(s: &str) -> String {
    s.to_uppercase()
}

pub fn copy(s: &str) -> Result<String, arboard::Error> {
    let mut c = arboard::Clipboard::new()?;
    c.set_text(upper(s))?;
    c.get_text()
}
