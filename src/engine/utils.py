from OpenGL.GL import *

vertex_shader = '''
#version 430 core

layout(location = 0) in vec3 aPos;

out vec4 v_uv;

void main() {
    v_uv = vec4( aPos, 1. );
    gl_Position = vec4(aPos, 1.0);
}
'''

def compileShader( source, type ):
    shader = glCreateShader(type)

    glShaderSource(shader, source)
    glCompileShader(shader)

    success = glGetShaderiv(shader, GL_COMPILE_STATUS)

    if not success:
        log = glGetShaderInfoLog(shader)
        print("Shader compile error:\n", log.decode("utf-8"))

        glDeleteShader(shader)
        return 0

    return shader


def linkProgram( shader ):
    compute_program = glCreateProgram()

    glAttachShader(compute_program, shader)
    glLinkProgram(compute_program)

    success = glGetProgramiv(compute_program, GL_LINK_STATUS)

    if not success:
        log = glGetProgramInfoLog(compute_program)
        print("Program link error:\n", log.decode("utf-8"))

    return compute_program