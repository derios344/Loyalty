use serde::Deserialize;
use std::fmt;

/// Regla de acumulación: cuántos centavos hay que gastar para ganar 1 punto,
/// y un multiplicador en porcentaje (100 = normal, 150 = x1.5 por nivel).
#[derive(Debug, Clone, Deserialize)]
pub struct EarnRule {
    pub cents_per_point: u64,
    #[serde(default = "default_multiplier")]
    pub multiplier_percent: u64,
}

fn default_multiplier() -> u64 {
    100
}

#[derive(Debug, PartialEq, Eq)]
pub enum EngineError {
    InvalidRule(&'static str),
    InvalidAmount(&'static str),
    InsufficientBalance { balance: i64, cost: i64 },
    Overflow,
}

impl fmt::Display for EngineError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            EngineError::InvalidRule(msg) => write!(f, "invalid rule: {msg}"),
            EngineError::InvalidAmount(msg) => write!(f, "invalid amount: {msg}"),
            EngineError::InsufficientBalance { balance, cost } => {
                write!(f, "insufficient balance: have {balance}, need {cost}")
            }
            EngineError::Overflow => write!(f, "arithmetic overflow"),
        }
    }
}

impl std::error::Error for EngineError {}

/// Puntos ganados por una compra. Los puntos parciales se descartan (redondeo hacia abajo).
pub fn calculate_points(amount_cents: u64, rule: &EarnRule) -> Result<u64, EngineError> {
    if rule.cents_per_point == 0 {
        return Err(EngineError::InvalidRule(
            "cents_per_point must be greater than 0",
        ));
    }
    if rule.multiplier_percent == 0 {
        return Err(EngineError::InvalidRule(
            "multiplier_percent must be greater than 0",
        ));
    }

    let base = amount_cents / rule.cents_per_point;
    let boosted = base
        .checked_mul(rule.multiplier_percent)
        .ok_or(EngineError::Overflow)?;
    Ok(boosted / 100)
}

#[derive(Debug, PartialEq, Eq)]
pub struct Redemption {
    pub new_balance: i64,
}

/// Valida un canje: el saldo nunca puede quedar negativo.
pub fn validate_redeem(balance: i64, cost: i64) -> Result<Redemption, EngineError> {
    if cost <= 0 {
        return Err(EngineError::InvalidAmount("cost must be greater than 0"));
    }
    if balance < 0 {
        return Err(EngineError::InvalidAmount("balance cannot be negative"));
    }
    if balance < cost {
        return Err(EngineError::InsufficientBalance { balance, cost });
    }
    Ok(Redemption {
        new_balance: balance - cost,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rule(cents_per_point: u64, multiplier_percent: u64) -> EarnRule {
        EarnRule {
            cents_per_point,
            multiplier_percent,
        }
    }

    #[test]
    fn earns_one_point_per_hundred_pesos() {
        // $1250,00 con 1 punto cada $100,00 = 12 puntos
        assert_eq!(calculate_points(125_000, &rule(10_000, 100)), Ok(12));
    }

    #[test]
    fn applies_tier_multiplier() {
        assert_eq!(calculate_points(125_000, &rule(10_000, 150)), Ok(18));
    }

    #[test]
    fn partial_points_are_discarded() {
        assert_eq!(calculate_points(9_999, &rule(10_000, 100)), Ok(0));
    }

    #[test]
    fn zero_cents_per_point_is_rejected() {
        assert!(matches!(
            calculate_points(1_000, &rule(0, 100)),
            Err(EngineError::InvalidRule(_))
        ));
    }

    #[test]
    fn zero_multiplier_is_rejected() {
        assert!(matches!(
            calculate_points(1_000, &rule(100, 0)),
            Err(EngineError::InvalidRule(_))
        ));
    }

    #[test]
    fn overflow_is_reported_not_wrapped() {
        assert_eq!(
            calculate_points(u64::MAX, &rule(1, 200)),
            Err(EngineError::Overflow)
        );
    }

    #[test]
    fn redeem_exact_balance_leaves_zero() {
        assert_eq!(validate_redeem(50, 50), Ok(Redemption { new_balance: 0 }));
    }

    #[test]
    fn redeem_deducts_cost() {
        assert_eq!(validate_redeem(80, 50), Ok(Redemption { new_balance: 30 }));
    }

    #[test]
    fn redeem_rejects_insufficient_balance() {
        assert_eq!(
            validate_redeem(49, 50),
            Err(EngineError::InsufficientBalance {
                balance: 49,
                cost: 50
            })
        );
    }

    #[test]
    fn redeem_rejects_non_positive_cost() {
        assert!(matches!(
            validate_redeem(100, 0),
            Err(EngineError::InvalidAmount(_))
        ));
        assert!(matches!(
            validate_redeem(100, -5),
            Err(EngineError::InvalidAmount(_))
        ));
    }

    #[test]
    fn redeem_rejects_negative_balance() {
        assert!(matches!(
            validate_redeem(-1, 10),
            Err(EngineError::InvalidAmount(_))
        ));
    }
}
