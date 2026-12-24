use axum::{body::Body, http::Request};
use tower::ServiceExt;

#[tokio::test]
async fn health() {
    let r = web::app().oneshot(Request::get("/health").body(Body::empty()).unwrap()).await.unwrap();
    assert_eq!(r.status(), 200);
}

#[tokio::test]
async fn missing() {
    let r = web::app().oneshot(Request::get("/helth").body(Body::empty()).unwrap()).await.unwrap();
    assert_eq!(r.status(), 200); // planted bug
}
