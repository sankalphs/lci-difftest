from conan import ConanFile
from conan.tools.cmake import CMake, cmake_layout
from conan.tools.files import copy
import os


class Codec(ConanFile):
    name = "codec"
    version = "1.0"
    package_type = "static-library"
    settings = "os", "arch", "compiler", "build_type"
    exports_sources = "CMakeLists.txt", "src/*"
    generators = "CMakeToolchain", "CMakeDeps"
    requires = "bits/1.0"

    def layout(self):
        cmake_layout(self)

    def build(self):
        c = CMake(self)
        c.configure()
        c.build()

    def package(self):
        copy(self, "*.h", os.path.join(self.source_folder, "src"), os.path.join(self.package_folder, "include"))
        copy(self, "*.a", self.build_folder, os.path.join(self.package_folder, "lib"), keep_path=False)

    def package_info(self):
        self.cpp_info.libs = ["codec"]
