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
    def __init__(self, scene, radius):
        self.radius = radius

        self.splat = DispatchCompute(compute_splat)

    def apply(self, scene, src, dest, mouse, color, strength):

        self.splat.setVec2(
            'u_resolution',
            scene.tex_width,
            scene.tex_height
        )

        self.splat.setVec2('u_mouse', *mouse)
        self.splat.setFloat('radius', self.radius)
        self.splat.setFloat('time', strength)
        self.splat.setVec3('color', *color)

        self.splat.setFloat(
            'u_aspect',
            scene.width / scene.height
        )

        src.toGPU(
            0, 0, GL_FALSE, 0,
            GL_READ_ONLY, GL_RGBA32F
        )

        dest.toGPU(
            1, 0, GL_FALSE, 0,
            GL_WRITE_ONLY, GL_RGBA32F
        )

        self.splat(
            (scene.tex_width + 15) // 16,
            (scene.tex_height + 15) // 16,
            1
        )

        glMemoryBarrier(
            GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
            GL_TEXTURE_FETCH_BARRIER_BIT
        )

        return dest, src

class MouseSplat:
    def __init__(self, scene, radius, color=[1., 1., 1.]):
        self.splat = Splat(scene, radius)
        self.color = color

        scene.on_render(self.render)

    def render(self, scene):

        if not (scene.mouse_pressed or scene.mouse_right_pressed):
            return

        F = (
            np.array(scene.mouse_pos) -
            np.array(scene.mouse_prev)
        )

        F[1] *= -1.

        x, y = scene.mouse_pos

        mouse = (
            x * scene.tex_width / scene.width,
            y * scene.tex_height / scene.height
        )

        if scene.mouse_pressed:

            scene.forces_r, scene.forces_w = self.splat.apply(
                scene,
                scene.forces_r,
                scene.forces_w,
                mouse,
                (F[0], F[1], 0.),
                scene.dt
            )

        if scene.mouse_right_pressed:

            scene.dye_r, scene.dye_w = self.splat.apply(
                scene,
                scene.dye_r,
                scene.dye_w,
                mouse,
                self.color,
                1.
            )