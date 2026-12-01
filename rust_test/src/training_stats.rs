
use serde::Serialize;

#[derive(Serialize)]
pub struct GenerationStats {
    pub generation: u64,
    pub best_score: f64,
    pub average_score: f64,
    pub best_unit_index: usize,
    pub max_balance_steps: u64,
    pub total_balance_steps: u64,
}

