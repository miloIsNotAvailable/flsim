# Example usage of API 

```python
from OpenGL.GL import *
from GLFW import GLFW

from Buffer import Buffer
from Program import Program

import ctypes
import numpy as np

class Scene( GLFW ):
    def __init__(self, window_w, window_h, title="", monitor=None, share=None):
        super().__init__(window_w, window_h, title, monitor, share)

    def render( self ):
        glClearColor(1., 0., 0., 1.0)
        glClear(GL_COLOR_BUFFER_BIT)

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

glfw = Scene( 800, 600, "OpenGL Test", None, None )

sizeof_float32 = ctypes.sizeof( ctypes.c_float )
inpData = np.array([1., 2., 3., 4., 5.], dtype=np.float32)

a = Program(shader)

inpVals = Buffer(
    GL_SHADER_STORAGE_BUFFER,
    len(inpData) * sizeof_float32, # or inpData.nbytes
    inpData,
    GL_DYNAMIC_COPY
)

idx = 0
inpVals.toGPU(idx)

a((len(inpData) + 64 - 1) // 64, 1, 1)

outs = inpVals.toCPU(dtype=np.float32)
print(outs)
    
glfw.loop()
```