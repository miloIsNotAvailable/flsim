from OpenGL.GL import *
import numpy as np

class Texture:
    def __init__( self, width, height,
                  internal_format=GL_RGBA16F,
                  target=GL_TEXTURE_2D,
                  level=0,
                  border=0,
                  format=GL_RGBA,
                  type=GL_FLOAT,
                  pixels=None ):

        self.width = width
        self.height = height

        self.internal_format = internal_format
        self.target = target
        self.level = level
        self.border = border
        self.format = format
        self.type = type
        self.pixels = pixels

        self.texture = glGenTextures(1)

        glBindTexture(self.target, self.texture)

        glTexImage2D(
            self.target,
            self.level,
            self.internal_format,
            self.width,
            self.height,
            self.border,
            self.format,
            self.type,
            self.pixels
        )

        glTexParameteri(self.target, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(self.target, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

        glTexParameteri(self.target, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(self.target, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)

    def bind(self, unit=0):
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(self.target, self.texture)

    def resize(self, width, height):
        self.width = width
        self.height = height

        glBindTexture(self.target, self.texture)

        glTexImage2D(
            self.target,
            self.level,
            self.internal_format,
            self.width,
            self.height,
            self.border,
            self.format,
            self.type,
            None
        )

        glBindTexture(self.target, 0)

    def toGPU( self, unit, level, layered, layer, access, format ):
        glBindImageTexture(
            unit,
            self.id(),
            self.level,
            layered,
            layer,
            access,
            self.internal_format
        )

    def clear( self, val=[0., 0., 0., 0.] ):
        zero = np.array(val, dtype=np.float32)

        glClearTexImage(
            self.id(),
            self.level,
            self.format,
            self.type,
            zero
        )

    def copy_from( self, source ):
        copy_width = min(self.width, source.width)
        copy_height = min(self.height, source.height)

        glCopyImageSubData(
            source.id(),
            source.target,
            source.level,
            0, 0, 0,

            self.id(),
            self.target,
            self.level,
            0, 0, 0,

            copy_width,
            copy_height,
            1
        )

    def toCPU( self, dtype=np.float32 ):
        glBindTexture(self.target, self.texture)

        data = glGetTexImage(
            self.target,
            self.level,
            self.format,
            self.type
        )

        return np.frombuffer(data, dtype=dtype).reshape(
            self.height,
            self.width,
            4
        ).copy()

    def id( self ):
        return self.texture