use rand::RngExt;
use serde::Serialize;
use serde::Deserialize;
use crate::{Cart, Pole, World};
use std::fs;

#[derive(Serialize)]
struct SSEI_sys_copy {
    MFBB: bool,
    MFBS: bool,
    MFDB: bool,

    by_balance_reward: f64,
    by_stopping_reward: f64,
    by_degrees_reward: f64,

    by_balance: bool,
    by_stopping: bool,
    by_degrees_bonus: f64,
}

#[derive(Deserialize, Default)]
#[serde(default)]
struct SSEI_sys {
    MFBB: bool,
    MFBS: bool,
    MFDB: bool,

    by_balance_reward: f64,
    by_stopping_reward: f64,
    by_degrees_reward: f64,

    by_balance: bool,
    by_stopping: bool,
    by_degrees_bonus: f64,

    stopping_delta: f64,
    old_pole_speed: f64,
    reward_timer: i32,
}

impl SSEI_sys {
    pub(crate) fn set_default(&mut self) {
        self.by_balance = false;
        self.by_stopping = false;
        self.by_degrees_bonus = 0.0;
    }
}

pub(crate) struct Statistic {
    balance_steps: usize,
    max_balance_steps: usize,
    total_balance_steps: usize,
}

impl Statistic {
    pub(crate) fn new() -> Self {
        Self {
            balance_steps: 0,
            max_balance_steps: 0,
            total_balance_steps: 0,
        }
    }
}

pub(crate) struct ScoreSystem {
    pub(crate) score: f64,
    perfect_condit  : i32,
    statistic: Statistic,
    SSEI: SSEI_sys,
}

impl ScoreSystem {
    pub(crate) fn new() -> Self {
        let json_settigns = include_str!("score_manual.json");

        let settings: SSEI_sys =
            serde_json::from_str(json_settigns)
                .expect("Ошибка загрузки настроек очков симуляции");

        Self {
            score: 0.0,
            perfect_condit : 0,
            statistic: Statistic::new(),
            SSEI: settings,
        }
    }

    pub(crate) fn check_situation(
        &mut self,
        cart: &mut Cart,
        pole: &mut Pole,
    ) {
        pole.normalize_values();

        self.SSEI.stopping_delta = pole.angle_velocity.abs() - self.SSEI.old_pole_speed.abs();

        self.SSEI.old_pole_speed = pole.angle_velocity;

        if pole.radians_normal > -0.1 && pole.radians_normal < 0.1 {
            if pole.radians_normal == 0.0{
                self.perfect_condit += 1;
                if self.perfect_condit >= 100{
                    pole.angle += rand::rng()
                        .random_range(-0.1_f64..=0.1_f64)
                        .to_radians();

                    self.perfect_condit = 0;
                }
            }
            self.statistic.balance_steps += 1;
            self.statistic.total_balance_steps += 1;

            self.statistic.max_balance_steps = self.statistic.max_balance_steps.max(self.statistic.balance_steps);

            if self.SSEI.reward_timer > 10 {
                let angle = pole.radians_normal * 180.0;

                self.SSEI.by_balance = true;

                self.SSEI.by_degrees_bonus = self.SSEI.by_degrees_reward + 1.0 - angle.abs() / 100.0;

                if self.SSEI.stopping_delta < 0.0 {
                    self.SSEI.by_stopping = true;
                }

                self.SSEI.reward_timer = 0;
            } else {
                self.SSEI.reward_timer += 1;
            }
        } 
        else {
            self.SSEI.reward_timer = 0;
            self.statistic.balance_steps = 0;
        }

        if cart.cartx < -200.0 || cart.cartx > 1900.0 {
            self.score -= 0.5;
        }
    }

    pub(crate) fn calculate_score(&mut self) -> f64 {
        if self.SSEI.by_balance && self.SSEI.MFBB {
            self.score += self.SSEI.by_balance_reward;
        }

        if self.SSEI.by_stopping && self.SSEI.MFBS {
            self.score += self.SSEI.by_stopping_reward;
        }

        if self.SSEI.by_degrees_bonus > 0.0
            && self.SSEI.MFDB
        {
            self.score += self.SSEI.by_degrees_bonus;
        }

        self.SSEI.set_default();

        self.score
    }

    pub(crate) fn get_statistics(&self) -> (usize, usize) {
        (
            self.statistic.max_balance_steps,
            self.statistic.total_balance_steps,
        )
    }

    pub(crate) fn reset_score(&mut self) {
        self.score = 0.0;
        self.statistic = Statistic::new();
    }
}
