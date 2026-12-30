from OpenGL.GL import *
from src.engine.Program import DispatchCompute

compute_project = '''
#version 430 core

layout(local_size_x = 16, local_size_y = 16) in;

layout(rgba16f, binding = 0) uniform image2D velOut;

layout(binding = 1) uniform sampler2D wTexture;
layout(binding = 2) uniform sampler2D pTexture;

uniform vec2 u_resolution;
uniform vec2 u_simResolution;

vec4 projection(ivec2 pixel, sampler2D w, sampler2D p)
{
    ivec2 size = textureSize(p, 0);

    ivec2 L = max(pixel + ivec2(-1, 0), ivec2(0));
    ivec2 R = min(pixel + ivec2( 1, 0), size - 1);
    ivec2 B = max(pixel + ivec2( 0,-1), ivec2(0));
    ivec2 T = min(pixel + ivec2( 0, 1), size - 1);

    float pL = texelFetch(p, L, 0).x;
    float pR = texelFetch(p, R, 0).x;
    float pB = texelFetch(p, B, 0).x;
    float pT = texelFetch(p, T, 0).x;

    vec4 velocity = texelFetch(w, pixel, 0);

    velocity.xy -= 0.5 * vec2(
        pR - pL,
        pT - pB
    );

    return velocity;
}

void main() {

    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);

    if (pixel.x >= int(u_resolution.x) ||
        pixel.y >= int(u_resolution.y))
        return;

    vec2 uv = (vec2(pixel) + 0.5) / u_resolution;
    vec4 uNew = projection( pixel, wTexture, pTexture );
    
    imageStore(velOut, pixel, uNew);
}
'''

class Project:
    def __init__( self, scene ):
        self.scene = scene

        self.proj = DispatchCompute( compute_project )

        self.proj.setVec2('u_resolution', scene.tex_width, scene.tex_height)
        self.proj.setVec2('u_simResolution', scene.width, scene.height)

        scene.on_render(self.render)

    def render( self, scene ):

        scene.forces_w.toGPU( 0, 0, GL_FALSE, 0, GL_READ_WRITE, GL_RGBA32F )
        scene.forces_r.bind(1)
        scene.pressure_r.bind(2)

        self.proj((scene.tex_width + 16 - 1) // 16, (scene.tex_height + 16 - 1) // 16, 1)

        glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT |
                        GL_TEXTURE_FETCH_BARRIER_BIT)

        scene.forces_r, scene.forces_w = scene.forces_w, scene.forces_r

        