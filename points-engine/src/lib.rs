pub mod rules;

use axum::{
    Json, Router,
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::{get, post},
};
use rules::{EarnRule, EngineError};
use serde::{Deserialize, Serialize};
use serde_json::json;

pub fn app() -> Router {
    Router::new()
        .route("/health", get(health))
        .route("/calculate", post(calculate))
        .route("/redeem/validate", post(redeem_validate))
}

async fn health() -> Json<serde_json::Value> {
    Json(json!({ "status": "ok" }))
}

#[derive(Deserialize)]
struct CalculateRequest {
    amount_cents: u64,
    rule: EarnRule,
}

#[derive(Serialize)]
struct CalculateResponse {
    points: u64,
}

async fn calculate(
    Json(req): Json<CalculateRequest>,
) -> Result<Json<CalculateResponse>, EngineError> {
    let points = rules::calculate_points(req.amount_cents, &req.rule)?;
    Ok(Json(CalculateResponse { points }))
}

#[derive(Deserialize)]
struct RedeemRequest {
    balance: i64,
    cost: i64,
}

#[derive(Serialize)]
struct RedeemResponse {
    allowed: bool,
    new_balance: i64,
}

async fn redeem_validate(
    Json(req): Json<RedeemRequest>,
) -> Result<Json<RedeemResponse>, EngineError> {
    let result = rules::validate_redeem(req.balance, req.cost)?;
    Ok(Json(RedeemResponse {
        allowed: true,
        new_balance: result.new_balance,
    }))
}

impl IntoResponse for EngineError {
    fn into_response(self) -> Response {
        let status = match self {
            EngineError::InsufficientBalance { .. } => StatusCode::CONFLICT,
            _ => StatusCode::UNPROCESSABLE_ENTITY,
        };
        (status, Json(json!({ "error": self.to_string() }))).into_response()
    }
}
