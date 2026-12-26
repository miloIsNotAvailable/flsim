from OpenGL.GL import *
from src.engine.Program import DispatchCompute

compute_boundary = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba32f, binding = 0) uniform image2D xOut;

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
    def __init__( self, scene, boundary ):
        self.scene = scene
        self.boundary = boundary

        self.bound = DispatchCompute( compute_boundary )

        scene.on_render(self.render)

    def render( self, scene ):

        # for b in ( 0, 3 ):

        self.bound.setVec2('u_resolution', scene.tex_width, scene.tex_height)
        # self.bound.setInt('boundary', b)
        
        self.bound.setFloat('scale', -1.)

        scene.forces_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F )
        scene.forces_r.bind(1)

        self.bound((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

        glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                        GL_TEXTURE_FETCH_BARRIER_BIT)

        scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

        self.bound.setVec2('u_resolution', scene.tex_width, scene.tex_height)
        # self.bound.setInt('boundary', b)
        
        self.bound.setFloat('scale', 1.)

        scene.pressure_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F )
        scene.pressure_r.bind(1)

        self.bound((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

        glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                        GL_TEXTURE_FETCH_BARRIER_BIT)

        scene.pressure_r, scene.pressure_w = scene.pressure_w, scene.pressure_r

        