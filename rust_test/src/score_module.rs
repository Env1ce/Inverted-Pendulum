use serde::Serialize;
use serde::Deserialize;

use crate::{Cart, Pole , World};
use std::fs;
#[derive(Serialize)]
struct SSEI_sys_copy{
    //______________________________________________________
    // Setting manual flags , reward values and reward flags
    //______________________________________________________

    // Setting reward by balance and manual flags for score
    
    MFBB               : bool,  // Manual flag by balance

    MFBS               : bool,  // Manual flag by stopping
    MFDB               : bool,  // Manual flag by degrees bonus
    by_balance_reward  : f64, // Setting reward value by balance
    by_stopping_reward : f64, // Setting reward value by stopping
    by_degrees_reward  : f64, // Setting reward value by degrees bonus


    // Setting reward by balance
    by_balance         : bool,  // Flag by balance tells do we need to give reward
    
    // Setting reward by stopping
    by_stopping        : bool, // Flag by stopping tells do we need to give reward
   
    // Setting reward bonus by degrees value
    by_degrees_bonus   : f64,
    
}
#[derive(Deserialize, Default)]
#[serde(default)]

struct SSEI_sys{
    //______________________________________________________
    // Setting manual flags , reward values and reward flags
    //______________________________________________________

    // Setting reward by balance and manual flags for score
    
    MFBB               : bool,  // Manual flag by balance

    MFBS               : bool,  // Manual flag by stopping
    MFDB               : bool,  // Manual flag by degrees bonus
    by_balance_reward  : f64, // Setting reward value by balance
    by_stopping_reward : f64, // Setting reward value by stopping
    by_degrees_reward  : f64, // Setting reward value by degrees bonus


    // Setting reward by balance
    by_balance         : bool,  // Flag by balance tells do we need to give reward
    
    // Setting reward by stopping
    by_stopping        : bool, // Flag by stopping tells do we need to give reward
   
    // Setting reward bonus by degrees value
    by_degrees_bonus   : f64,

    stopping_delta     : f64,

    old_pole_speed     : f64,

    reward_timer       : i32
    
}
impl SSEI_sys{

    pub(crate) fn set_default(&mut self){

        self.by_balance       = false;
        self.by_stopping      = false;
        self.by_degrees_bonus = 0.0;


    }


}
#[derive(Serialize)]
pub(crate) struct Statistic{
    balance_steps : usize,
    max_balance_steps : usize,
    total_balance_steps : usize
}
impl Statistic{
    pub(crate)fn new() -> Self{
        Self { balance_steps: 0, max_balance_steps: 0, total_balance_steps: 0 }
    }
/*
    pub(crate) fn update()
    pub(crate)fn save_statistic_json(){
        data

    }
 */
}


pub(crate) struct ScoreSystem{
    pub(crate) score : f64,
    statistic : Statistic,
    SSEI  : SSEI_sys,
}
impl ScoreSystem{
    pub(crate) fn new() -> Self{
        let json_settigns = include_str!("score_manual.json");

        
        let settings : SSEI_sys = 
            serde_json::from_str(json_settigns)
                .expect("Ошибка загрузки настроек очков сималяции");
        

        Self { 
            score: 0.0, 
            statistic : Statistic::new(),
            SSEI: settings,
         }
    }
    pub(crate) fn check_situation(&mut self, cart: &mut Cart, pole: &mut Pole){

        // Setting default score values
        

        // Normalizing values
        pole.normalize_values();
        self.SSEI.stopping_delta = pole.angle_velocity.abs() - self.SSEI.old_pole_speed.abs();
        self.SSEI.old_pole_speed = pole.angle_velocity;

        // Checking if we need to give reward
        if pole.radians_normal > -0.1 && pole.radians_normal < 0.1 {
            if self.SSEI.reward_timer > 10{
                let angle = pole.radians_normal * 180.0;
                self.SSEI.by_balance = true;
                self.SSEI.by_degrees_bonus = self.SSEI.by_degrees_reward as f64 + 1.0 - angle.abs() / 100.0;
                if self.SSEI.stopping_delta < 0.0{
                    self.SSEI.by_stopping = true
                }
                self.SSEI.reward_timer = 0;
            }
            else {
                self.SSEI.reward_timer += 1;
            }
        }
        else {
            self.SSEI.reward_timer = 0;
        }
        if cart.cartx < -200.0 || cart.cartx > 1900.0{
            self.score -= 0.5;
        }
        
    }
    pub(crate) fn calculate_score(&mut self) -> f64{

        // Balance reward
        if self.SSEI.by_balance             && self.SSEI.MFBB{ self.score += self.SSEI.by_balance_reward; }

        // Stopping reward
        if self.SSEI.by_stopping            && self.SSEI.MFBS{ self.score += self.SSEI.by_stopping_reward;}

        // By degrees bonus
        if self.SSEI.by_degrees_bonus > 0.0 && self.SSEI.MFDB{ self.score += self.SSEI.by_degrees_bonus;  }
        
    
        self.SSEI.set_default();
        return self.score.clone();
    }
    pub(crate) fn reset_score(&mut self){
        self.score = 0.0;
    }

}