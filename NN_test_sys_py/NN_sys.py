import math


class Neuron:
    def __init__(self , weights , bias):
        self.weights = weights
        
        self.bias = bias
        self.a = 0 
        self.z = 0
    def Calculate(self , data):
        self.wr = len(self.weights)
        self.z = 0
        i = len(data)
        if not self.wr == i:
            raise RuntimeError("Data lenght does not match weights length")
        for index in range(i):
            self.z += self.weights[index] * data[index]
        self.z += self.bias
        self.a = math.tanh(self.z)
        return self.a
class Layer:
    def __init__(self, layer_weights , layer_bias):
        self.incoming_data = []
        self.layer_outdata = []
        self.layer         = []


        self.layer_weights = layer_weights
        self.layer_bias = layer_bias
        for i in range(len(layer_weights)):
            self.layer.append(
                Neuron(self.layer_weights[i] , self.layer_bias[i])
            )

    def Calculate(self , data):
        self.incoming_data = data
        self.layer_outdata.clear()
        for neuron in self.layer:
            self.layer_outdata.append(neuron.Calculate(data))
        return self.layer_outdata
    
class NerualNetwork:
    def __init__(self , nerual_network):
        self.percptron = []
        self.network_start = []
        self.network_end = []

    def CreateNetwork(self , percpt_list):# percpt_list like ["Incoming data"4 , 6 , 5 , 4 , 1 "Outcoming data"]
        self.percptron.clear()
        for layer_data in percpt_list:
            self.percptron.append(Layer(layer_data[0] , layer_data[1]))
            
    def CalculateNetwork(self , incoming_data):
        data = incoming_data
        for layer in self.percptron:
            data = layer.Calculate(data)
        return data
