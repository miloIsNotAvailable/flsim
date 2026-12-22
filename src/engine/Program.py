from OpenGL.GL import *
from src.engine.utils import compileShader

def barrier( barrier ):
    glMemoryBarrier(barrier)

class Program:

    def __init__( self ):

        # shader = compileShader( src )
        # computeProgram = linkProgram( shader )
        self._program = glCreateProgram()
        # self.attach( shader )

    def create( self ):
        compute_program = glCreateProgram()
        return compute_program

    def attach( self, shader ):
        glAttachShader(self._program, shader)

    def link( self ):

        glLinkProgram(self._program)

        success = glGetProgramiv(self._program, GL_LINK_STATUS)

        if not success:
            log = glGetProgramInfoLog(self._program)
            print("Program link error:\n", log.decode("utf-8"))

        return self._program

    def use(self):
        glUseProgram(self._program)

    def unuse(self):
        glUseProgram(0)

    def id(self):
        return self._program

    def delete(self):
        glDeleteProgram(self._program)

    def uniformLocation(self, name):
        return glGetUniformLocation(self._program, name)

    def setFloat(self, name, value):
        self.use()
        glUniform1f(self.uniformLocation(name), value)

    def setInt(self, name, value):
        self.use()
        glUniform1i(self.uniformLocation(name), value)

    def setVec2(self, name, x, y):
        self.use()
        glUniform2f(self.uniformLocation(name), x, y)

    def setVec3(self, name, x, y, z):
        self.use()
        glUniform3f(self.uniformLocation(name), x, y, z)

    def setVec4(self, name, x, y, z, w):
        self.use()
        glUniform4f(self.uniformLocation(name), x, y, z, w)

class DispatchCompute( Program ):
    def __init__(self, src):
        super().__init__()
        shader = compileShader( src, type=GL_COMPUTE_SHADER )
        self.attach( shader )
        self.link()

    def __call__( self, groupsX, groupsY, groupsZ ):
        self.use()
        glDispatchCompute( groupsX, groupsY, groupsZ )

        