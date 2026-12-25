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

    vec2 gradient = texture(uVelocity, uv).xy;

    FragColor = vec4(
        gradient,
        0.0,
        1.0
    );
}
'''

compute_advect = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba32f, binding = 0) uniform image2D substanceOut;

layout(binding = 1) uniform sampler2D substanceTexture;
layout(binding = 2) uniform sampler2D velocityTexture;

uniform vec2 u_resolution;
uniform float time;
uniform float decay;

vec4 bilerp(sampler2D sam, vec2 uv, vec2 tsize) {

    vec2 pos = uv / tsize - 0.5;
    vec2 size = vec2(textureSize(sam, 0));
    vec2 texel_size = 1.0 / size;
    
    vec2 base = floor(pos);
    vec2 f = fract(pos);

    vec2 uv00 = (base + vec2(0.5, 0.5)) * texel_size;
    vec2 uv10 = (base + vec2(1.5, 0.5)) * texel_size;
    vec2 uv01 = (base + vec2(0.5, 1.5)) * texel_size;
    vec2 uv11 = (base + vec2(1.5, 1.5)) * texel_size;

    vec4 a = texture(sam, uv00);
    vec4 b = texture(sam, uv10);
    vec4 c = texture(sam, uv01);
    vec4 d = texture(sam, uv11);

    return mix(
        mix(a, b, f.x),
        mix(c, d, f.x),
        f.y
    );
}

vec4 advect(vec2 coords, float timestep, float rdx) {
    vec2 tex_size = 1.0 / u_resolution;

    vec4 uNew = bilerp(
        velocityTexture,
        coords,
        tex_size
    );

    vec2 pos = coords - uNew.xy * timestep;

    vec4 xNew = bilerp(
        substanceTexture,
        pos,
        tex_size
    );

    float d = 1.0 + decay * timestep;

    return xNew / d;
}

void main() {

    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec2 uv = (vec2(pixel) + 0.5) / u_resolution;

    vec4 xNew = advect(
        uv,
        time,
        u_resolution.y / u_resolution.x
    );

    imageStore(substanceOut, pixel, xNew);
}
'''

class Advect:
    def __init__( self, scene ):
        self.scene = scene

        # self.program = Program()
        # self.program.attach(compileShader(vertex_shader, GL_VERTEX_SHADER))
        # self.program.attach(compileShader(fragment_shader, GL_FRAGMENT_SHADER))
        # self.program.link()

        self.adv = DispatchCompute( compute_advect )

        scene.on_render(self.render)

    def render( self, scene ):

        self.adv.setVec2('u_resolution', scene.tex_width, scene.tex_height)
        self.adv.setFloat('time', scene.dt)
        self.adv.setFloat('decay', 0.)

        scene.forces_w.toGPU(0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F)

        scene.forces_r.bind(1)
        scene.forces_r.bind(2)

        self.adv(
            (scene.tex_width + 16 - 1) // 16,
            (scene.tex_height + 16 - 1) // 16,
            1
        )

        glMemoryBarrier(
            GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
            GL_TEXTURE_FETCH_BARRIER_BIT
        )

        scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

class AdvectDye:
    def __init__( self, scene ):
        self.scene = scene

        # self.program = Program()
        # self.program.attach(compileShader(vertex_shader, GL_VERTEX_SHADER))
        # self.program.attach(compileShader(fragment_shader, GL_FRAGMENT_SHADER))
        # self.program.link()

        self.adv = DispatchCompute( compute_advect )

        scene.on_render(self.render)

    def render( self, scene ):

        self.adv.setVec2('u_resolution', scene.tex_width, scene.tex_height)
        self.adv.setFloat('time', scene.dt)
        self.adv.setFloat('decay', 0.)
        scene.dye_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F )

        scene.dye_r.bind(1)
        scene.forces_r.bind(2)

        self.adv((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

        glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                        GL_TEXTURE_FETCH_BARRIER_BIT)

        # self.read, self.write = self.write, self.read
        scene.dye_r, scene.dye_w = scene.dye_w, scene.dye_r

        # outs = self.inpVals.toCPU(dtype=np.float32)
        # print(outs)
        # print( self.read.toCPU() )

        