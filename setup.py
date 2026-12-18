import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext


class DepthAIBuild(build_ext):
    def build_extension(self, ext):
        root = Path(os.environ.get("DEPTHAI_K3_BUILD", "build/native")).resolve()
        root = root / sysconfig.get_config_var("SOABI")
        build = root / "build"
        subprocess.run(["bash", "configure.sh", sys.executable], check=True)
        subprocess.run(
            ["cmake", "--build", build, "--target", "depthai", "-j", os.getenv("JOBS", "8")],
            check=True,
        )
        # The exact extension suffix also checks that CMake chose the build interpreter's ABI.
        output = Path(self.get_ext_fullpath(ext.name))
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(build / output.name, output)
        notices = output.parent / "depthai_k3_licenses"
        notices.mkdir(exist_ok=True)
        for dep in (
            "sdk",
            "sdk/depthai-core",
            "sdk/depthai-core/shared/depthai-shared",
            "sdk/depthai-core/shared/depthai-bootloader-shared",
            "XLink",
            "spdlog",
            "FP16",
            "libnop",
            "ghc_filesystem",
        ):
            shutil.copyfile(root / dep / "LICENSE", notices / f"{Path(dep).name}.txt")


setup(ext_modules=[Extension("depthai", [])], cmdclass={"build_ext": DepthAIBuild})
