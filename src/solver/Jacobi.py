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

layout(rgba32f, binding = 0) uniform image2D substanceOut;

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
    vec4 xL = texelFetch(x, coords + ivec2(-1, 0), 0);
    vec4 xR = texelFetch(x, coords + ivec2( 1, 0), 0);
    vec4 xB = texelFetch(x, coords + ivec2( 0,-1), 0);
    vec4 xT = texelFetch(x, coords + ivec2( 0, 1), 0);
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
    def __init__( self, scene, alpha, rBeta ):
        self.scene = scene

        self.jac = DispatchCompute( compute_jacobi )
        self.alpha = alpha
        self.rBeta = rBeta

        self.original = Texture(
            scene.tex_width,
            scene.tex_height
            # GL_RGBA32F
        )

        scene.on_render(self.render)

    def render( self, scene ):


        if (self.original.width != scene.tex_width or
            self.original.height != scene.tex_height):
            self.original.resize(scene.tex_width, scene.tex_height)

        self.original.copy_from(scene.forces_r)

        self.original.bind(2)
        for i in range( 40 ):

            alpha = self.alpha ** 2 / scene.dt
            rBeta = 1. / (4 + alpha)

            # print( alpha )

            self.jac.setVec2('u_resolution', scene.tex_width, scene.tex_height)
            self.jac.setFloat('alpha', alpha)
            self.jac.setFloat('rBeta', rBeta)
            self.jac.setFloat('time', scene.dt)


            scene.forces_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA16F )
            scene.forces_r.bind(1)

            self.jac((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

            glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                            GL_TEXTURE_FETCH_BARRIER_BIT)

            scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

class JacobiDye:
    def __init__( self, scene, alpha, rBeta ):
        self.scene = scene

        self.jac = DispatchCompute( compute_jacobi )
        self.alpha = alpha
        self.rBeta = rBeta

        self.original = Texture(
            scene.tex_width,
            scene.tex_height
            # GL_RGBA32F
        )

        self.original.copy_from(scene.dye_r)

        scene.on_render(self.render)

    def render( self, scene ):

        if (self.original.width != scene.tex_width or
            self.original.height != scene.tex_height):
            self.original.resize(scene.tex_width, scene.tex_height)

        self.original.bind(2)
        for i in range( 40 ):

            alpha = self.alpha ** 2 / scene.dt
            rBeta = 1. / (4 + alpha)

            # print( alpha )

            self.jac.setVec2('u_resolution', scene.tex_width, scene.tex_height)
            self.jac.setFloat('alpha', alpha)
            self.jac.setFloat('rBeta', rBeta)
            self.jac.setFloat('time', scene.dt)


            scene.dye_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA16F )
            scene.dye_r.bind(1)

            self.jac((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

            glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                            GL_TEXTURE_FETCH_BARRIER_BIT)

            scene.dye_r, scene.dye_w = scene.dye_w, scene.dye_r

        