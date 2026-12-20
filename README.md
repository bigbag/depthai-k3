# depthai-k3

Native **DepthAI v2 Python bindings for Linux riscv64**, including SpacemiT K3. Target systems: Debian 13, Ubuntu 24.04 and Bianbu 4. Supported interpreters: standard GIL-enabled CPython 3.11, 3.12, 3.13 and 3.14. Target camera: Luxonis megaAI with Myriad X and a color sensor on CAM_A. Import as `depthai`. No x86 host, USB forwarding, inference server or vendor-specific compiler is required.

**Linux riscv64 port:** Liashkov Pavel. **Original SDK:** [Luxonis DepthAI Python v2.34.0.0](https://github.com/luxonis/depthai-python/tree/v2.34.0.0) and [depthai-core](https://github.com/luxonis/depthai-core).

This is an independent build port, not an official Luxonis release. It builds the Python extension from the [upstream source distribution](https://pypi.org/project/depthai/2.34.0.0/#files), including the matching depthai-core. It does not install the upstream CLI, C++ SDK, stubs or DepthAI v3. OpenCV integration in the C++ SDK is disabled; use NumPy frames with system OpenCV if needed.

## Build on Linux riscv64

Use Bash, GNU coreutils, tar, gzip, sed, curl with CA certificates, CMake 3.22+, Ninja, a C++17 compiler, Python headers matching the chosen interpreter, and development packages for libusb 1.0, libarchive, zlib, bzip2, liblzma and nlohmann-json. The build never calls a package manager or sudo. On Debian, Ubuntu or Bianbu, install the prerequisites for the distro Python with:

```sh
sudo apt-get install --no-install-recommends cmake ninja-build g++ curl ca-certificates \
  python3-dev python3-venv python3-numpy libusb-1.0-0-dev libarchive-dev \
  zlib1g-dev libbz2-dev liblzma-dev nlohmann-json3-dev
```

Run in the checkout as a regular user. Choose the interpreter before creating the environment. `pip wheel` installs setuptools and pybind11 in an isolated build environment. The system pybind11 package is not required.

```sh
PYTHON=python3  # or an absolute path to python3.11, python3.12, python3.13 or python3.14
"$PYTHON" -m venv --system-site-packages .venv
.venv/bin/python -m pip wheel --no-deps -w dist .
.venv/bin/python -m pip install --no-index --find-links=dist 'depthai==2.34.0.0+k3.2'
.venv/bin/python smoke.py
```

For a non-system interpreter supply its matching headers and NumPy. `python3-numpy` from the OS is only for its own Python. If necessary, install NumPy in that environment before the offline install. Use a fresh venv rather than one with an unmanaged `depthai*.so`.

## Examples

Run these from the checkout or extracted source archive after installing the wheel.
They work over SSH without a desktop, OpenCV or a model download.

| Command | What it does |
| --- | --- |
| `.venv/bin/python examples/frames.py` | Read a grayscale NumPy array through a real `ImgFrame` and measure a region. No camera needed. |
| `.venv/bin/python examples/devices.py` | List available cameras and their MXIDs without starting a pipeline. |
| `.venv/bin/python examples/capture.py photo.jpg --dry-run` | Build and serialize the camera graph without opening a device or file. |
| `.venv/bin/python examples/capture.py photo.jpg` | Save a JPEG encoded on the camera. |
| `.venv/bin/python examples/capture.py clip.h264` | Record 150 frames of raw H.264 encoded on the camera. |

See the [usage guide](examples/README.md) for selecting a device, handling frame data,
playing a recording and diagnosing USB problems. Set up [USB access](#usb-check) before capture.

## Multiple Python versions

Install the desired interpreters first. Each build selects the calling interpreter for both CMake and the SDK's version scripts. Each ABI gets a separate CMake cache and precompiled headers. Only the verified downloads are shared.

```sh
set -e
for minor in 11 12 13 14; do
    env=".venv-3.$minor"
    "python3.$minor" -m venv "$env"
    "$env/bin/python" -m pip wheel --no-deps -w dist .
done
```

The result is **one wheel per CPython ABI**, not `abi3`. These are native Linux wheels, not manylinux: build on the target system or an equivalent userspace with compatible glibc, libstdc++ and shared libraries. `depthai.__version__` reports the original SDK version; the wheel version has the local `+k3.2` suffix.

`bash configure.sh /path/to/python` only prepares the SDK and configures CMake. For this direct invocation or `pip wheel --no-build-isolation`, first install `setuptools>=77` and `pybind11==3.0.1` in that environment. `sources.lock` pins the SDK, XLink, spdlog, FP16, libnop, ghc_filesystem and two Luxonis firmware packages by SHA-256. The first build needs network access. A checksum failure stops the build. Downloads and intermediates stay under `build/native` by default. Set `DEPTHAI_K3_BUILD` to a dedicated absolute directory for a persistent cache. Use a fresh directory when changing SDK or toolchain. Do not edit extracted copies. Reduce `JOBS` from 8 on memory-constrained boards.

The CMake overlay uses system libraries and native XLink instead of Hunter's binary caches. Precompiled headers reduce C++ compilation work; the AprilTag binding opts out to avoid ambiguous types. The host extension uses the system ISA, not A100-only instructions. Camera pipelines execute on Myriad X.

## USB check

The default smoke test imports the module, creates a pipeline and enumerates devices. It does not prove capture. For a user in `plugdev` (or substitute an existing local camera group), allow both pre-boot and running USB IDs:

```sh
echo 'SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="03e7", ATTR{idProduct}=="2485|f63b|f63c", GROUP="plugdev", MODE="0660"' | sudo tee /etc/udev/rules.d/80-depthai-k3.rules
sudo udevadm control --reload-rules
```

Reconnect the camera and log in again after any group change. Stop other camera clients, then run `.venv/bin/python smoke.py --camera`. It must receive one 320x180 color frame; no images are saved. No device, multiple devices, an unexpected frame or a timeout fail the check.

## Distribution

The Linux riscv64 port uses [MITNC-1.0](LICENSE). Luxonis code retains its [MIT license](LICENSE-MIT). Dependencies retain their own licenses. No models, SDK archives or firmware binaries are checked into this port. The locally built wheel embeds Luxonis firmware; review the applicable third-party and firmware distribution terms before sharing binaries.
