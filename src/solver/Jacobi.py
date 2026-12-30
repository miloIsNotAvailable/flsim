from OpenGL.GL import *
from src.engine.Program import Program, DispatchCompute
import numpy as np
from src.engine.utils import compileShader, vertex_shader

from src.engine.Buffer import Buffer

from src.engine.Texture import Texture
from src.engine.Framebuffer import Framebuffer

compute_jacobi = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba16f, binding = 0) uniform writeonly restrict image2D substanceOut;

layout(binding = 1) uniform sampler2D xTexture;
layout(binding = 2) uniform sampler2D bTexture;

uniform vec2 u_resolution;

uniform float alpha;
uniform float rBeta;
uniform float time;

vec4 jacobi(ivec2 coords,
              sampler2D x,
              sampler2D b,
              vec2 tsize)
{
    ivec2 size = textureSize(x, 0);

    ivec2 L = max(coords + ivec2(-1, 0), ivec2(0));
    ivec2 R = min(coords + ivec2( 1, 0), size - 1);
    ivec2 B = max(coords + ivec2( 0,-1), ivec2(0));
    ivec2 T = min(coords + ivec2( 0, 1), size - 1);

    vec4 xL = texelFetch(x, L, 0);
    vec4 xR = texelFetch(x, R, 0);
    vec4 xB = texelFetch(x, B, 0);
    vec4 xT = texelFetch(x, T, 0);
    vec4 bC = texelFetch(b, coords, 0);

    vec4 xNew = (xL + xR + xB + xT + alpha * bC) * rBeta;

    return xNew;
}


void main() {

    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec2 uv = (vec2(pixel) + .5) / u_resolution;
    vec4 xNew = jacobi( pixel, xTexture, bTexture, 1./u_resolution );
    
    imageStore(substanceOut, pixel, xNew);
}
'''

class Jacobi:
    def __init__(self, iterations=40):
        self.jac = DispatchCompute(compute_jacobi)
        # self.alpha = alpha
        self.iterations = iterations

    def solve(self, scene, x_read, x_write, b, alpha, rBeta):

        # alpha = self.alpha ** 2 / scene.dt
        # rBeta = 1. / (4. + alpha)

        self.jac.setVec2(
            'u_resolution',
            scene.tex_width,
            scene.tex_height
        )

        self.jac.setFloat('alpha', alpha)
        self.jac.setFloat('rBeta', rBeta)

        b.bind(2)

        for _ in range(self.iterations):

            # x_write.toGPU(0, GL_WRITE_ONLY)
            x_write.toGPU( 0, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RGBA32F )
            x_read.bind(1)

            self.jac(
                (scene.tex_width + 15) // 16,
                (scene.tex_height + 15) // 16,
                1
            )

            glMemoryBarrier(
                GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                GL_TEXTURE_FETCH_BARRIER_BIT
            )

            x_read, x_write = x_write, x_read

        return x_read, x_write

class DiffuseVelocity:
    def __init__(self, scene, kappa=10.):
        self.solver = Jacobi( iterations=20 )
        self.kappa = kappa
        self.original = Texture( scene.tex_width, scene.tex_height )

        scene.on_render(self.render)

    def render(self, scene):

        self.original.copy_from( scene.forces_r )

        alpha = self.kappa ** 2 / scene.dt
        rBeta = 1. / (4. + alpha)

        scene.forces_r, scene.forces_w = self.solver.solve(
            scene,
            scene.forces_r,
            scene.forces_w,
            self.original,
            alpha=alpha,
            rBeta=rBeta
        )

class Pressure:
    def __init__(self, scene, x=1.):
        self.solver = Jacobi(iterations=40)
        self.x = x

        self.original = Texture( scene.tex_width, scene.tex_height )

        scene.on_render(self.render)

    def render(self, scene):

        # scene.pressure_r.clear()
        scene.pressure_w.clear()

        scene.pressure_r, scene.pressure_w = self.solver.solve(
            scene,
            scene.pressure_r,
            scene.pressure_w,
            scene.divergence,
            alpha=-(self.x**2),
            rBeta=.25
        )
  
class DiffuseDye:
    def __init__(self, scene, alpha):
        self.solver = Jacobi(iterations=40)
        self.alpha=alpha

        self.original = Texture( scene.tex_width, scene.tex_height )

        scene.on_render(self.render)

    def render(self, scene):

        self.original.copy_from( scene.dye_r )

        alpha = self.alpha ** 2 / scene.dt
        rBeta = 1. / (4. + alpha)

        scene.dye_r, scene.dye_w = self.solver.solve(
            scene,
            scene.dye_r,
            scene.dye_w,
            self.original,
            alpha=alpha,
            rBeta=rBeta
        )