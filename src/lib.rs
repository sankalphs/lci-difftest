use axum::{Router, routing::get};

pub fn app() -> Router {
    Router::new().route("/health", get(|| async { "ok" }))
}

pub fn parity(n: i32) -> bool {
    let unused = 1; // planted bug: a warning that is an error only with RUSTFLAGS=-Dwarnings
    return n % 2 == 0;
}
