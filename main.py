import pygame
import glfw
from OpenGL.GL import *
import sys
import numpy as np
import random
import os
import threading
import multiprocessing
from gen_saver import SaveLoadGen
from console_module import DeveloperConsole

import time
import rust_module
from rust_module import Simulation
from render_module import Render
from training_logger import save_generation
if __name__ == "__main__":
    devcon = DeveloperConsole()
    if os.name == "nt":
        p = multiprocessing.Process(target=devcon.ShowConsole)
    else:
        p = threading.Thread(target=devcon.ShowConsole, daemon=True)
    if os.environ.get("PENDULUM_AUTOSTART") == "1":
        devcon.startsimulation.value = True
    p.start()
    while not devcon.startsimulation.value:

        if devcon.quit_com.value:
            sys.exit()
        time.sleep(0.01)
    pygame.init()

    glfw.init()

    # Inicialization SaveLoadGen
    slg = SaveLoadGen()

    # Setting up screen
    if devcon.render.value:
        screen = glfw.create_window(1700 , 900,  "Inverted Pendulum" , None , None)
        
        glfw.set_window_pos(screen , 100,100) 
        glfw.make_context_current(screen)
        glViewport(0 , 0 , 1700 , 900)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, 1700, 900, 0, -1, 1)
        glMatrixMode(GL_MODELVIEW)

        glLoadIdentity()
        glClearColor(0 , 0 , 0 , 0)
    # Creating Enviroment
    class Environment:
        def __init__(self):
            self.gravity = 900# Gravity pixel per second^2
            self.k = 4# Environment resist
            self.dt = 0# Delta time
            self.b = 4# Environment resist another
            if devcon.render.value:
                self.screen = screen
           
                self.frame_counter = 0
            
                self.width , self.height = glfw.get_window_size(screen)
                self.render = 1






    # MainLoop variables
    running = True
    if devcon.render.value:
        clock = pygame.time.Clock()
    steps = 0

    units_quantity = 10000
    # Inicialization Systems
    world = Environment()
    simulation = Simulation()
    def CreateRandomSimulation(start_angle : float = 180.0 , architecture : list = [5 ,4 , 3, 1]):
        weights_box = []# putting neurons here
        bias_box = []
        for inputs, neurons in zip(architecture, architecture[1:]):
            layer = []
            bias = []
            for neuron_ in range(neurons):
                weights = []
                for inputs_ in range(inputs):
                    weights.append(random.uniform(-3.0 , 3.0))
                bias.append(random.uniform(-1.0 , 1.0))
                layer.append(weights)
            weights_box.append(layer)
            bias_box.append(bias)
        
        simulation.create_simulation(
            units_quantity ,
            weights_box,
            bias_box,
            start_angle
        )
    def LoadLastSimulation():
        #CreateRandomSimulation(5.0)
        lg =  slg.LoadLastGen()
        simulation.create_simulation(units_quantity ,lg["weights"] , lg["bias"] , 180)
    if devcon.brandnewsim.value:
        CreateRandomSimulation()
        print("Creating")
        devcon.brandnewsim.value = False
    else:
        LoadLastSimulation()
    buffer = np.zeros((units_quantity, 3), dtype=np.float64)


    # Best unit : [-9.117011746541309, 4.569619100723747, -7.344724531657647, -5.944618933983124]
    if devcon.render.value:
        render = Render()


    # Timer when reseting simulation
    if devcon.render.value:
        max_frame = 2.5 * 60000
    if devcon.render.value:
        showfps = 3000
    gens_created = 0

    world.frame_counter = 0.083333
    if devcon.render.value:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    multiprocessing.freeze_support()


    running = True
    while running:
        if devcon.render.value:
            glfw.poll_events()
        if devcon.quit_com.value or (devcon.render.value and glfw.window_should_close(screen)):
            running = False
            break
        if devcon.brandnewsim.value:
            CreateRandomSimulation()
            simulation.reset_simulation()
            steps = 0
            devcon.brandnewsim.value = False
        # Timer update
        if devcon.render.value:

            frame_counter = pygame.time.get_ticks()
            clock.tick()
        if devcon.get_fps.value:
            devcon.get_fps.value = False
            devcon.showfps_cur_fps.value = clock.get_fps()



        if steps > 18000 or devcon.savegen.value:
            devcon.savegen.value = False
            save_generation(simulation, gens_created + 1)
            steps = 0
            slg.SaveGen(*simulation.reset_simulation())
            lastgen = slg.LoadLastGen()
            simulation.create_simulation(units_quantity , lastgen["weights"] , lastgen["bias"] , 180.0)
            if devcon.render.value:
                max_frame += 2.5 * 60000
            gens_created += 1
            print(steps)
        
        # Screen Clear
        if devcon.render.value:
            glClear(GL_COLOR_BUFFER_BIT)

        # Render first 100 units
        #world.dt = clock.tick(60)/1000#type:ignore
        if not devcon.pause_com.value:
            simulation.step(buffer)
            steps += 1

        if devcon.render.value:
            for unit_data in buffer[devcon.render_range[0]:devcon.render_range[1]]:

                    glBegin(GL_QUADS)
                    render.cart(unit_data[0] , 700)
                    glEnd()
                    glLineWidth(7)
                    glBegin(GL_LINES)

                    render.pole_line(unit_data[0] + 100 , 700 , unit_data[1] , unit_data[2])
                    glEnd()
                    render.weight(unit_data[1] , unit_data[2])




            glfw.swap_buffers(screen)


    print(f"Generations created: {gens_created}")
    sys.exit()
