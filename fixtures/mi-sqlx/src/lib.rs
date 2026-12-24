pub static M: sqlx::migrate::Migrator = sqlx::migrate!("./migrations");

pub fn q() -> &'static str {
    #[cfg(feature = "bad")]
    let _ = sqlx::query!("select id, planted from t");
    "ok"
}

#[test]
fn count() {
    assert_eq!(M.iter().count(), 1);
}
