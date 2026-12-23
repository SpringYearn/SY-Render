# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows OpenGL upload to a Blender-owned RGBA16F texture."""
import ctypes as c
import gpu

gl = c.WinDLL('opengl32.dll', winmode=0x800)
gl.wglGetCurrentContext.restype = c.c_void_p
gl.glGetIntegerv.argtypes = (c.c_uint, c.POINTER(c.c_int))
gl.glBindTexture.argtypes = (c.c_uint, c.c_uint)
gl.glTexSubImage2D.argtypes = (c.c_uint,c.c_int,c.c_int,c.c_int,c.c_int,c.c_int,
                              c.c_uint,c.c_uint,c.c_void_p)
gl.glIsTexture.argtypes = (c.c_uint,)
gl.glIsTexture.restype = c.c_ubyte
gl.glGetError.restype = c.c_uint
for fn in (gl.glGetIntegerv, gl.glBindTexture, gl.glTexSubImage2D):
    fn.restype = None


def state(key):
    value = c.c_int()
    gl.glGetIntegerv(key, c.byref(value))
    return value.value


def update(buffer, width, height, pixels):
    if (not gl.wglGetCurrentContext() or gpu.platform.backend_type_get() != 'OPENGL'
            or not pixels.flags.c_contiguous or pixels.nbytes != width * height * 8):
        raise ValueError('Unsupported SY upload')
    if not buffer or buffer.width != width or buffer.height != height:
        buffer = gpu.types.GPUOffScreen(width, height, format='RGBA16F')
    name = buffer.color_texture
    if (not name or not gl.glIsTexture(name) or state(0x88EF) or state(0x0CF0)
            or state(0x0CF2) or state(0x0CF3) or state(0x0CF4)):
        # A PBO, byte swap, custom row stride or skips require Blender's path.
        raise ValueError('Incompatible pixel unpack state')
    old = state(0x8069)
    try:
        gl.glBindTexture(0x0DE1, name)
        if state(0x8069) != name:
            raise RuntimeError('Cannot bind SY texture')
        gl.glTexSubImage2D(0x0DE1, 0, 0, 0, width, height, 0x1908, 0x140B, pixels.ctypes.data)
        if gl.glGetError():
            raise RuntimeError('OpenGL rejected half upload')
    finally:
        gl.glBindTexture(0x0DE1, old)
    return buffer
