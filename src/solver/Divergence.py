from OpenGL.GL import *
from src.engine.Program import Program, DispatchCompute

from src.engine.Texture import Texture


compute_divergence = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba32f, binding = 0) uniform image2D divOut;

layout(binding = 1) uniform sampler2D wTexture;

uniform vec2 u_resolution;
uniform vec2 u_simResolution;

float divergence(vec2 coords,
                  vec2 tsize,
                  sampler2D w)
{
    vec4 wL = texture(w, coords - vec2(1., 0.) * tsize);
    vec4 wR = texture(w, coords + vec2(1., 0.) * tsize);
    vec4 wB = texture(w, coords - vec2(0., 1.) * tsize);
    vec4 wT = texture(w, coords + vec2(0., 1.) * tsize);
    
    float div = 0.5 * (
        (wR.x - wL.x) +
        (wT.y - wB.y) 
    );  

  return div;
}

void main() {

    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec2 uv = (vec2(pixel)) / u_resolution;
    float wNew = divergence( uv, 1./u_resolution, wTexture );
    
    imageStore(divOut, pixel, vec4( wNew, 0., 0., 1. ));
}
'''

class Divergence:
    def __init__( self, scene ):
        self.scene = scene

        self.div = DispatchCompute( compute_divergence )
        self.div.setVec2('u_resolution',scene.tex_width, scene.tex_height)
        self.div.setVec2('u_simResolution',scene.width, scene.height)

        scene.on_render(self.render)

    def render( self, scene ):

        scene.divergence.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F )
        scene.forces_r.bind(1)

        self.div((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

        glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                        GL_TEXTURE_FETCH_BARRIER_BIT)

        # print( scene.divergence.toCPU() )
        # scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

        