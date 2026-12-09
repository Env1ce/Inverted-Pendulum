import random

arch = [5 , 4 , 3, 2 , 1]

for inputs, neurons in zip(arch, arch[1:]):
    print(inputs  , neurons)
