from OpenGL.GL import *
from src.engine.Program import DispatchCompute

compute_boundary = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba16f, binding = 0) uniform image2D xOut;

layout(binding = 1) uniform sampler2D xTexture;

uniform vec2 u_resolution;
// uniform int boundary;
uniform float scale;

vec4 neumann(vec2 coords,
             vec2 off,
             float scale,
             sampler2D x )
{
  vec4 bv = scale * texture(x, coords + off);
  
  return bv;
}

void main() {

    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec2 uv = (vec2(pixel) + .5) / u_resolution;

    if (pixel.x == 0) {

        vec2 off = vec2(1., 0.) / u_resolution;
        vec4 bv = neumann(uv, off, scale, xTexture);

        imageStore(xOut, pixel, bv);

    } else if( pixel.x == int(u_resolution.x - 1) ) {
        vec2 off = vec2(-1., 0.) / u_resolution;
        vec4 bv = neumann(uv, off, scale, xTexture);

        imageStore(xOut, pixel, bv);
    } else if( pixel.y == 0 ) {
        vec2 off = vec2(0., 1.) / u_resolution;
        vec4 bv = neumann(uv, off, scale, xTexture);

        imageStore(xOut, pixel, bv);
    } else if( pixel.y == int(u_resolution.y - 1) ) {
        vec2 off = vec2(0., -1.) / u_resolution;
        vec4 bv = neumann(uv, off, scale, xTexture);

        imageStore(xOut, pixel, bv);
    }

    else {
        imageStore(xOut, pixel, texelFetch(xTexture, pixel, 0));
    }
}
'''

class Neumann:
    def __init__(self):
        self.bound = DispatchCompute(compute_boundary)

    def apply(self, scene, texture_read, texture_write, scale):

        self.bound.setVec2(
            'u_resolution',
            scene.tex_width,
            scene.tex_height
        )

        self.bound.setFloat('scale', scale)

        texture_write.toGPU(
            0, 0, GL_FALSE, 0,
            GL_WRITE_ONLY, GL_RGBA32F
        )

        texture_read.bind(1)

        self.bound(
            (scene.tex_width + 15) // 16,
            (scene.tex_height + 15) // 16,
            1
        )

        glMemoryBarrier(
            GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
            GL_TEXTURE_FETCH_BARRIER_BIT
        )

        return texture_write, texture_read

class NeumannVelocity:
    def __init__( self, scene ):
        self.boundary = Neumann()

        scene.on_render( self.render )

    def render( self, scene ):
        scene.forces_r, scene.forces_w = self.boundary.apply(
            scene,
            scene.forces_r,
            scene.forces_w,
            scale=-1.0
        )

class NeumannPressure:
    def __init__( self, scene ):
        self.boundary = Neumann()

        scene.on_render( self.render )

    def render( self, scene ):
        scene.pressure_r, scene.pressure_w = self.boundary.apply(
            scene,
            scene.pressure_r,
            scene.pressure_w,
            scale=1.0
        )