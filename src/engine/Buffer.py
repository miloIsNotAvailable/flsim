from OpenGL.GL import *
import numpy as np

class Buffer():

    def __init__( self, target, size, src, usage ):
        self._target = target
        self._usage = usage
        self._size = size

        self._buffer = glGenBuffers(1)

        glBindBuffer(self._target, self._buffer)

        glBufferData(
            self._target,
            self._size,
            src,
            self._usage
        )

    def toGPU( self, idx ):
        glBindBuffer( self._target, self._buffer )
        glBindBufferBase( self._target, idx, self._buffer )

    def bindGPU( self, idx ):
        self.toGPU( idx )
        idx+=1

    def update( self, data, dataSize, off ):
        glBindBuffer(self._target, self._buffer)

        glBufferSubData(
            self._target,
            off,
            dataSize,
            data
        )

    def toCPU(self, dtype=np.float32):
        glBindBuffer(self._target, self._buffer)

        raw = glGetBufferSubData(
            self._target,
            0,
            self._size
        )

        return np.frombuffer(raw, dtype=dtype).copy()

    def bind(self, target=None):
        glBindBuffer(target or self._target, self.id())

    def id( self ):
        return self._buffer 




