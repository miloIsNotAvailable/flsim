from OpenGL.GL import *
import numpy as np

class Texture:
    def __init__(self, width, height, internal_format=GL_RGBA32F):
        self.width = width
        self.height = height

        self.texture = glGenTextures(1)

        glBindTexture(GL_TEXTURE_2D, self.texture)

        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            internal_format,
            width,
            height,
            0,
            GL_RGBA,
            GL_FLOAT,
            None
        )

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)

    def bind(self, unit=0):
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(GL_TEXTURE_2D, self.texture)

    def resize(self, width, height):
        self.width = width
        self.height = height

        glBindTexture(GL_TEXTURE_2D, self.texture)

        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA16F,
            width,
            height,
            0,
            GL_RGBA,
            GL_FLOAT,
            None
        )

        glBindTexture(GL_TEXTURE_2D, 0)

    def toGPU( self, unit, level, layered, layer, access, format ):
        glBindImageTexture(
            unit,
            self.id(),
            level,
            layered,
            layer,
            access,
            format
        )

    def clear( self, val=[0., 0., 0., 0.] ):
        zero = np.array(val, dtype=np.float32)

        glClearTexImage(
            self.id(),
            0,
            GL_RGBA,
            GL_FLOAT,
            zero
        )

    def copy_from(self, source):
        copy_width = min(self.width, source.width)
        copy_height = min(self.height, source.height)

        glCopyImageSubData(
            source.id(),
            GL_TEXTURE_2D,
            0,
            0, 0, 0,

            self.id(),
            GL_TEXTURE_2D,
            0,
            0, 0, 0,

            copy_width,
            copy_height,
            1
        )

    def toCPU(self):
        glBindTexture(GL_TEXTURE_2D, self.texture)

        data = glGetTexImage(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            GL_FLOAT
        )

        return np.frombuffer(data, dtype=np.float32).reshape(
            self.height,
            self.width,
            4
        ).copy()

    def id(self):
        return self.texture