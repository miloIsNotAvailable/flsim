import glfw
from OpenGL.GL import *

class GLFW:
    def __init__(self, window_w, window_h, title="", monitor=None, share=None):

        if not glfw.init():
            raise RuntimeError("GLFW initialization failed")

        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)

        self.window = glfw.create_window(
            window_w,
            window_h,
            title,
            monitor,
            share
        )

        if not self.window:
            glfw.terminate()
            raise RuntimeError("Window creation failed")

        glfw.make_context_current(self.window)
        # V-Sync :DD
        glfw.swap_interval(1)

        print("OpenGL:", glGetString(GL_VERSION).decode())
        print("GLSL:", glGetString(GL_SHADING_LANGUAGE_VERSION).decode())

        self.running = True
        self.dt = 0.0
        self.time = glfw.get_time()
        self.frame = 0

    def update(self, window, width, height):
        pass

    def render(self):
        pass

    def loop(self):
        glfw.set_window_size_callback(self.window, self.update)
        while self.running and not glfw.window_should_close(self.window):

            now = glfw.get_time()
            self.dt = now - self.time
            self.time = now

            glfw.poll_events()

            # self.update()
            self.render()

            glfw.swap_buffers(self.window)

            self.frame += 1

        glfw.destroy_window(self.window)
        glfw.terminate()

    def close(self):
        self.running = False

    def keyPressed(self, key):
        return glfw.get_key(self.window, key) == glfw.PRESS