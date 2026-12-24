from conan import ConanFile
from conan.tools.cmake import CMake


class App(ConanFile):
    settings = "os", "arch", "compiler", "build_type"
    generators = "CMakeToolchain", "CMakeDeps"
    requires = "codec/1.0"

    def build(self):
        c = CMake(self)
        c.configure()
        c.build()
