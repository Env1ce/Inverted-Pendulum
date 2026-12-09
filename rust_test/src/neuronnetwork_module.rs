use std::{f64, result, vec};

use rand::RngExt;
use rand::rngs::SmallRng;

//for future random weights generator
// rand::thread_rng().gen_range(1..=100);
struct Neuron{
    weights_list : Vec<f64>, // All links data
    z : f64, // sum before activation
    b : f64, // bias
    a : f64, // after activation
}
impl Neuron{
    pub(crate) fn new() -> Self{

        Self
        {
            weights_list : Vec::new(),
            z     : 0.0,
            b     : 0.0,
            a     : 0.0,
        }
    } 
    fn set_neuron(&mut self , weights : Vec<f64> ,bias: f64){

        self.b = bias;
        self.weights_list.clear();
        for weight in weights{
            self.weights_list.push(weight);
        }
    
    }
    fn calculate_vector(&mut self , incoming_data: &[f64]) -> f64{
        
        if incoming_data.len() != self.weights_list.len(){
            panic!("Incoming data number does not match weight's number.")
        }

        self.z = 0.0;
        for i in 0..incoming_data.len(){

            self.z += self.weights_list[i] * incoming_data[i];
        }

        self.z += self.b;
        self.a = self.z.tanh();
        
        return self.a;
    }
}
struct Layer{
    layer   : Vec<Neuron>,
    weights : Vec<Vec<f64>>,

}
impl Layer{
    pub (crate) fn new() -> Self{


        Self
        {
            layer  : Vec::new(),
            weights: Vec::new(),
           
        }

    }
    fn set_layer_weights(&mut self , weights : Vec<Vec<f64>> ,  ){
        self.weights.clear();
        for weight in weights{
            self.weights.push(weight);
        }
    }
    fn fill_layer(&mut self , neuron_quantity : i32 ,bias : Vec<f64>){
        for i  in 0..neuron_quantity{
            let mut neuron = Neuron::new();

            neuron.set_neuron(self.weights[i as usize].clone() , bias[i as usize]);
            
            self.layer.push(neuron);
        }
    }

    fn calculate_z(&mut self , layer_data : &[f64]) -> Vec<f64>{
        
        let mut results: Vec<f64> = Vec::new();
        for neuron in self.layer.iter_mut() {
            let neuron_copy = neuron.calculate_vector(layer_data);
            results.push(neuron_copy);
        }
        return results;
    }
}
pub(crate) struct NeuronNetwork{
    // Setting collectable variables
    cartx          : f64,
    cart_velocity  : f64,


    sin            : f64,
    cos            : f64,
    angle_velocity : f64,
    // Setting neuron weights
    perceptron : Vec<Layer>,
    network_data : Vec<(Vec<Vec<f64>> , Vec<f64>)>,
    incoming_data : Vec<f64>,

}
impl NeuronNetwork{
    pub (crate) fn new() -> Self{
        Self
        {   

            cartx : 0.0,
            cart_velocity : 0.0,

            angle_velocity : 0.0,
            sin : 0.0,
            cos : 0.0,
            perceptron : Vec::new(),
            network_data : Vec::new(),
            incoming_data : Vec::new()
        }
    }
    // Inizialization of 1 cart network not whole N carts
    pub (crate)fn init_network(&mut self , network_data : Vec<(Vec<Vec<f64>> , Vec<f64>)>){
        self.perceptron.clear();
        self.network_data.clear();
        self.network_data = network_data.clone();
        for (weights , bias) in network_data{
            let mut layer = Layer::new();
            layer.set_layer_weights(weights);
            layer.fill_layer(bias.len() as i32, bias);
            self.perceptron.push(layer);
        }

    }
    // 
    pub (crate)fn get_variables(&mut self , cartx : f64 , cart_velocity: f64 , pole_angle : f64 , angle_velocity : f64){
        self.cartx = cartx;
        self.cart_velocity = cart_velocity;
        self.sin = pole_angle.sin();
        self.cos = pole_angle.cos();


        self.angle_velocity = angle_velocity;
    }
    pub(crate) fn normalize_values(&mut self){
        self.cartx = (self.cartx - 750.0)/750.0;
        self.cart_velocity = self.cart_velocity/300.0;
        self.angle_velocity = self.angle_velocity/10.0;
    }
    pub (crate)fn set_data_vector(&mut self){
        self.incoming_data.clear();
        self.incoming_data.push(self.cartx);
        self.incoming_data.push(self.cart_velocity);
        self.incoming_data.push(self.sin);
        self.incoming_data.push(self.cos);
        self.incoming_data.push(self.angle_velocity);

    }
    pub (crate)fn calculate_action(&mut self) ->f64{
        self.set_data_vector();
        let mut data = self.incoming_data.clone();
        for layer in self.perceptron.iter_mut(){
            data = layer.calculate_z(&data);
        }
        return data[0];
    }
    pub(crate) fn return_network_data(&self) -> (Vec<Vec<Vec<f64>>>, Vec<Vec<f64>>){

        return self.network_data.iter().cloned().unzip();
    }

}
