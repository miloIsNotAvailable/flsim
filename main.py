from OpenGL.GL import *
from src.engine.GLFW import GLFW
import glfw

from src.engine.Buffer import Buffer
from src.engine.Program import Program, DispatchCompute
from src.engine.Array import VArray

from src.solver.Splat import MouseSplat
from src.solver.Advect import AdvectVelocity, AdvectDye
from src.solver.Jacobi import DiffuseVelocity, Pressure, DiffuseDye
from src.solver.Divergence import Divergence
# from src.solver.Pressure import Pressure
from src.solver.Project import Project
from src.solver.Neumann import NeumannPressure, NeumannVelocity

from src.engine.Texture import Texture

import ctypes
import numpy as np
from src.engine.utils import compileShader 

vertex_shader = '''
#version 430 core

layout(location = 0) in vec3 aPos;

out vec4 v_uv;

void main() {
    v_uv = vec4( aPos, 1. );
    gl_Position = vec4(aPos, 1.0);
}
'''

fragment_shader = '''
#version 430 core

in vec4 v_uv;
out vec4 FragColor;

uniform vec2 u_resolution;

void main() {

    vec2 st = gl_FragCoord.xy / u_resolution.xy;

    st.x = 2 * st.x - 1.;
    st.x *= u_resolution.x / u_resolution.y; 
    
    FragColor = vec4(cos(st.xy), 1., 1.0);
}
'''


frag_shader = '''
#version 430 core

out vec4 FragColor;
uniform sampler2D uVelocity;
uniform vec2 u_resolution;

void main() {
    vec2 uv = gl_FragCoord.xy  / u_resolution;

    vec4 gradient = texture(uVelocity, uv);

    FragColor = gradient;
}
'''

class Scene( GLFW ):
    def __init__(self, window_w, window_h, title="", monitor=None, share=None):
        super().__init__(window_w, window_h, title, monitor, share)

        self.width = window_w
        self.height = window_h

        self.mouse_pos = (0.0, 0.0)
        self.mouse_prev = (0.0, 0.0)
        self.mouse_delta = (0.0, 0.0)
        self.mouse_pressed = False
        self.mouse_right_pressed = False

        self.tex_width = 512
        self.tex_height = 512

        self.dye_r = Texture( self.tex_width, self.tex_height )
        self.dye_w = Texture( self.tex_width, self.tex_height )
        
        self.forces_r = Texture( self.tex_width, self.tex_height )
        self.forces_w = Texture( self.tex_width, self.tex_height )

        self.pressure_r = Texture( self.tex_width, self.tex_height )
        self.pressure_w = Texture( self.tex_width, self.tex_height )
        
        self.divergence = Texture( self.tex_width, self.tex_height )

        self.program = Program()
        self.program.attach(compileShader(vertex_shader, GL_VERTEX_SHADER))
        self.program.attach(compileShader(frag_shader, GL_FRAGMENT_SHADER))
        self.program.link()

        self.program.setVec2( "u_resolution", WIDTH, HEIGHT )

        self._render_fns = []

    def _update_mouse(self):

        self.mouse_prev = self.mouse_pos

        x, y = glfw.get_cursor_pos(self.window)
        self.mouse_pos = (x, y)

        self.mouse_delta = (
            self.mouse_pos[0] - self.mouse_prev[0],
            self.mouse_pos[1] - self.mouse_prev[1]
        )

        self.mouse_pressed = (
            glfw.get_mouse_button(
                self.window,
                glfw.MOUSE_BUTTON_LEFT
            ) == glfw.PRESS
        )

        self.mouse_right_pressed = (
            glfw.get_mouse_button(
                self.window,
                glfw.MOUSE_BUTTON_RIGHT
            ) == glfw.PRESS
        )


    def on_render(self, fn):
        self._render_fns.append(fn)
        return fn

    def update( self, window, width, height ):
        self.width = width
        self.height = height

        self.program.setVec2( "u_resolution", width, height )

        # self.tex_width = 512
        # self.tex_height = 512

        # glViewport(0, 0, width, height)

        # self.dye_r.resize( self.tex_width, self.tex_height ) 
        # self.dye_w.resize( self.tex_width, self.tex_height ) 
        # self.forces_r.resize( self.tex_width, self.tex_height ) 
        # self.forces_w.resize( self.tex_width, self.tex_height ) 
        # self.divergence.resize( self.tex_width, self.tex_height ) 
        # self.pressure_r.resize( self.tex_width, self.tex_height ) 
        # self.pressure_w.resize( self.tex_width, self.tex_height ) 

        # glViewport(0, 0, width, height)
    
    def render(self):
        self._update_mouse()
        # glViewport(0, 0, self.tex_width, self.tex_height)

        glViewport(0, 0, self.tex_width, self.tex_height)
        for fn in self._render_fns:
            fn(self)


        glViewport(0, 0, self.width, self.height)
        glClear(GL_COLOR_BUFFER_BIT)
        # scene.forces_r.bind(0)
        # self.program.setVec2('u_resolution', scene.width, scene.height)
        self.program.use()
        self.dye_r.bind(0)

        glDrawArrays(GL_TRIANGLES, 0, 6)

shader = '''
    #version 430
    layout(local_size_x = 64) in;

    layout(std430, binding = 0) buffer Vals
    {
        float vals[];
    };

    void main() {
        uint id = gl_GlobalInvocationID.x;

        if( id >= vals.length() ) return;

        vals[id] += 1.;
    }
'''
WIDTH = 800
HEIGHT = 800
scene = Scene( WIDTH, HEIGHT, "OpenGL Test", None, None )

vertices = np.array([
    -1.0, -1.0, 0.0,
     1.0, -1.0, 0.0,
    -1.0,  1.0, 0.0,

    -1.0,  1.0, 0.0,
     1.0, -1.0, 0.0,
     1.0,  1.0, 0.0,
], dtype=np.float32)

vbo = Buffer(
    GL_ARRAY_BUFFER,
    vertices.nbytes,
    vertices,
    GL_STATIC_DRAW
)

vao = VArray()
vao.attach(
    vbo,
    index=0,
    size=3,
    dtype=GL_FLOAT,
    
    stride=3 * 4,
    offset=0
)

# program = Program()
# program.attach(compileShader(vertex_shader, GL_VERTEX_SHADER))
# program.attach(compileShader(fragment_shader, GL_FRAGMENT_SHADER))
# program.link()

# program.setVec2( "u_resolution", WIDTH, HEIGHT )

# sizeof_uint32 = ctypes.sizeof( ctypes.c_uint32 )
# sizeof_float32 = ctypes.sizeof( ctypes.c_float )

# inpData = np.array([1., 2., 3., 4., 5.], dtype=np.float32)

# a = DispatchCompute( shader )

# inpVals = Buffer(
#     GL_SHADER_STORAGE_BUFFER,
#     len(inpData) * sizeof_float32,
#     inpData,
#     GL_DYNAMIC_COPY
# )

# idx = 0
# inpVals.toGPU(idx)

# a((len(inpData) + 64 - 1) // 64, 1, 1)

# outs = inpVals.toCPU(dtype=np.float32)
# print(outs)

AdvectVelocity( scene )
DiffuseVelocity( scene, kappa=100.01 )
NeumannVelocity( scene )
MouseSplat( scene, .05, color=[.4, .4, 1.] )
Divergence( scene )
Pressure( scene, x=1. )
NeumannPressure( scene )
Project( scene )
AdvectDye( scene )
# DiffuseDye( scene, 1. )

# @scene.on_render
# def draw(scene):
#     glClearColor(0.1, 0.1, 0.1, 1.0)
#     glClear(GL_COLOR_BUFFER_BIT)
#     # program.use()
#     vao.bind()
#     glDrawArrays(GL_TRIANGLES, 0, len( vertices ) // 3)
    
scene.loop()
