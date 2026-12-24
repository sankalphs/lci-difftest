from conan import ConanFile
from conan.tools.files import copy
import os


class Greet(ConanFile):
    name = "greet"
    version = "1.0"
    package_type = "header-library"
    exports_sources = "src/*"

    def package(self):
        copy(self, "*.h", os.path.join(self.source_folder, "src"), os.path.join(self.package_folder, "include"))

    def package_id(self):
        self.info.clear()
