from OpenGL.GL import *

class Framebuffer:
    def __init__( self, tex ):
        self.fbo = glGenFramebuffers(1)

        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)

        glFramebufferTexture2D(
            GL_FRAMEBUFFER,
            GL_COLOR_ATTACHMENT0,
            GL_TEXTURE_2D,
            tex.id(),
            0
        )

        status = glCheckFramebufferStatus(GL_FRAMEBUFFER)

        if status != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"Framebuffer incomplete: {status}")

        glBindFramebuffer(GL_FRAMEBUFFER, 0)

    def bind(self):
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)

    def unbind( self ):
        glBindFramebuffer(GL_FRAMEBUFFER, 0)