from OpenGL.GL import *
from src.engine.Program import Program, DispatchCompute
import numpy as np
from src.engine.utils import compileShader, vertex_shader

from src.engine.Buffer import Buffer

from src.engine.Texture import Texture
from src.engine.Framebuffer import Framebuffer

fragment_shader = '''
#version 430 core

out vec4 FragColor;
uniform sampler2D uVelocity;

void main() {
    vec2 uv = gl_FragCoord.xy / vec2(textureSize(uVelocity, 0));

    vec4 gradient = texture(uVelocity, uv);

    FragColor = gradient;
}
'''

compute_splat = '''
#version 430
layout(local_size_x = 16, local_size_y=16) in;

layout(std430, binding = 0) buffer Vals
{
    float vals[];
};

layout(rgba32f, binding = 0) readonly uniform image2D uVelocityRead;
layout(rgba32f, binding = 1) writeonly uniform image2D uVelocityWrite;

uniform vec2 u_resolution;
uniform vec2 u_mouse;
uniform vec3 color;
uniform float radius;
uniform float time;
uniform float u_aspect;

void main() {
    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec4 velocity = imageLoad(uVelocityRead, pixel);

    vec2 st = (vec2(pixel) + 0.5) / u_resolution;

    st = 2.0 * st - 1.0;
    // st.x *= u_resolution.x / u_resolution.y;
    st.x *= u_aspect;
    
    vec2 m_uv = u_mouse / u_resolution.xy;
    m_uv.y = 1. - m_uv.y;
    m_uv = 2. * m_uv - 1.;

    // m_uv.x *= u_resolution.x / u_resolution.y;
    m_uv.x *= u_aspect;

    vec2 d = st - m_uv;
    float acc = exp( -dot( d, d ) / (radius * radius) );
    
    imageStore(uVelocityWrite, pixel, vec4( velocity.xyz + time * color * acc, 1. ));
}
'''

class Splat:
    def __init__( self, radius, scene ):
        self.radius = radius
        self.scene = scene

        # self.program = Program()
        # self.program.attach(compileShader(vertex_shader, GL_VERTEX_SHADER))
        # self.program.attach(compileShader(fragment_shader, GL_FRAGMENT_SHADER))
        # self.program.link()

        # self.read = Texture( scene.width, scene.height )
        # self.write = Texture( scene.width, scene.height )

        # self.fbo_read = Framebuffer( self.read )
        # self.fbo_write = Framebuffer( self.write )

        self.splat = DispatchCompute( compute_splat )

        self.inpData = np.array([1., 2., 3., 4., 5.], dtype=np.float32)

        self.inpVals = Buffer(
            GL_SHADER_STORAGE_BUFFER,
            self.inpData.nbytes,
            self.inpData,
            GL_DYNAMIC_COPY
        )

        scene.on_render(self.render)

    def render( self, scene ):

        if scene.mouse_pressed or scene.mouse_right_pressed:

            F = np.array(scene.mouse_pos) - np.array(scene.mouse_prev)
            F[1] *= -1.

            # length = np.linalg.norm(F)
            # if length > 0.0:
            #     F /= length

            # F *= 0.3

            x, y = scene.mouse_pos

            sim_x = x * scene.tex_width / scene.width
            sim_y = y * scene.tex_height / scene.height

            self.inpVals.toGPU(0)

            self.splat.setVec2('u_resolution', scene.tex_width, scene.tex_height)
            self.splat.setVec2('u_mouse', sim_x, sim_y)
            self.splat.setFloat('radius', self.radius)

            self.splat.setFloat(
                'u_aspect',
                scene.width / scene.height
            )


            groups = (
                (scene.tex_width + 15) // 16,
                (scene.tex_height + 15) // 16,
                1
            )

            # Force splat
            if scene.mouse_pressed:
                self.splat.setFloat('time', scene.dt)
                self.splat.setVec3('color', F[0], F[1], 0.)

                scene.forces_r.toGPU(0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F)
                scene.forces_w.toGPU(1, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F)

                self.splat(*groups)

                glMemoryBarrier(
                    GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                    GL_TEXTURE_FETCH_BARRIER_BIT
                )

                scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

            # Dye splat
            if scene.mouse_right_pressed:
                self.splat.setFloat('time', 1.)
                self.splat.setVec3('color', 0.4, 0.4, 1.)

                scene.dye_r.toGPU(0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F)
                scene.dye_w.toGPU(1, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F)

                self.splat(*groups)

                glMemoryBarrier(
                    GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                    GL_TEXTURE_FETCH_BARRIER_BIT
                )

                scene.dye_r, scene.dye_w = scene.dye_w, scene.dye_r

            # print( scene.forces_r.toCPU() )

        # glViewport(0, 0, scene.width, scene.height)

        # scene.dye_r.bind(0)
        # # scene.forces_r.bind(0)

        # self.program.use()
        # glDrawArrays(GL_TRIANGLES, 0, 6)

        