use std::io::IsTerminal;

#[test]
fn long_runs() {
    assert_eq!(codec::rle(&"x".repeat(123)), "123x");
}

#[test]
#[cfg(feature = "hex")]
fn hex() {
    assert_eq!(codec::hex(&[0, 171, 255]), "00abff");
}

#[test]
#[cfg(feature = "url")]
fn url() {
    assert_eq!(codec::url("a b/ü"), "a%20b%2F%C3%BC");
}

#[test]
#[ignore = "planted: overflow in debug"]
fn checksum_wraps() {
    assert_eq!(codec::checksum(&[200, 100]), 44);
}

#[test]
fn tty() {
    println!("DIFF::rs_tty={}{}", std::io::stdin().is_terminal(), std::io::stdout().is_terminal());
}
