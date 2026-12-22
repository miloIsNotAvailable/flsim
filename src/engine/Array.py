import ctypes
from OpenGL.GL import *

class VArray:

    def __init__(self):
        self._array = glGenVertexArrays(1)

    def bind(self):
        glBindVertexArray(self._array)

    def unbind(self):
        glBindVertexArray(0)

    def attach(self, buffer, index, size, dtype=GL_FLOAT,
               normalized=GL_FALSE, stride=0, offset=0):

        self.bind()
        buffer.bind(GL_ARRAY_BUFFER)

        glVertexAttribPointer(
            index,
            size,
            dtype,
            normalized,
            stride,
            ctypes.c_void_p(offset)
        )

        glEnableVertexAttribArray(index)

    def attachInt(self, buffer, index, size, dtype=GL_INT,
                  stride=0, offset=0):

        self.bind()
        buffer.bind(GL_ARRAY_BUFFER)

        glVertexAttribIPointer(
            index,
            size,
            dtype,
            stride,
            ctypes.c_void_p(offset)
        )

        glEnableVertexAttribArray(index)

    def id(self):
        return self._array

    def delete(self):
        glDeleteVertexArrays(1, [self._array])