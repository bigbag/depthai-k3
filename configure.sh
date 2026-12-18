#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "$0")" && pwd)
if [[ $(uname -sm) != 'Linux riscv64' ]]; then
    echo 'Build natively on Linux riscv64 with the development libraries in README.md.' >&2
    exit 1
fi
# Use the PEP 517 interpreter, not the first Python found by CMake.
python=$("${1:-python3}" -c 'import sys; print(sys.executable)')
abi=$("$python" -c '
import sys, sysconfig
if sys.implementation.name != "cpython" or not (3, 11) <= sys.version_info[:2] <= (3, 14) or sysconfig.get_config_var("Py_GIL_DISABLED"):
    sys.exit("Use a standard CPython 3.11, 3.12, 3.13 or 3.14 interpreter")
print(sysconfig.get_config_var("SOABI"))')
pybind=$("$python" -m pybind11 --cmakedir)
root=$(realpath -m "${DEPTHAI_K3_BUILD:-$project/build/native}")
mkdir -p "$root/downloads" "$root/$abi"
cd "$root/$abi"
resources=build/depthai-core/resources
mkdir -p "$resources"
stage=$(mktemp -d "$PWD/.stage-XXXXXX")
trap 'rm -rf "$stage"' EXIT

# Verify cached artifacts too: the SDK itself trusts existing firmware files.
while read -r sha name url; do
    dest=$root/downloads/$name
    if [[ ! -f $dest ]]; then
        curl --proto '=https' --proto-redir '=https' -fLsS --retry 3 "$url" -o "$stage/$name"
        echo "$sha  $stage/$name" | sha256sum -c -
        mv "$stage/$name" "$dest"
    else
        echo "$sha  $dest" | sha256sum -c -
    fi
    if [[ $name == *.tgz ]]; then
        dir=${name%.tgz}
        mkdir "$stage/$dir"
        tar -xzf "$dest" -C "$stage/$dir" --strip-components=1
    else
        cp -p "$dest" "$resources/$name"
    fi
done < "$project/sources.lock"

# Only the Python module is exported. Hunter's C++ package export assumes
# dependency targets and an install prefix that do not exist here.
sed -i '/^export(TARGETS /d; /^file(RELATIVE_PATH DEPTHAI_DEPENDENCIES_INSTALLATION_PATH_REL /d' "$stage/sdk/depthai-core/CMakeLists.txt"
cp "$project/cmake/depthaiDependencies.cmake" "$stage/sdk/depthai-core/cmake/"
# The source archive has no Git revision. Without git installed upstream
# otherwise reports 2.34.0.0.dev0+dev instead of the release version.
sed -i 's/^set(BUILD_COMMIT "dev")$/set(BUILD_COMMIT "")/' "$stage/sdk/CMakeLists.txt"
cat "$project/cmake/bindings.cmake" >> "$stage/sdk/CMakeLists.txt"
# Preserve archive timestamps for Ninja, especially the PCH inputs.
cp -a "$stage"/* .

# Do not inherit a parent checkout's commit as the SDK version. The build
# timestamp is a compile definition on every binding, so keep it stable.
export GIT_CEILING_DIRECTORIES=$PWD
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(stat -c %Y sdk/LICENSE)}
cmake -S sdk -B build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DHUNTER_ENABLED=OFF \
    -Dpybind11_DIR:PATH="$pybind" -DPYBIND11_FINDPYTHON=ON -DPYBIND11_LTO_CXX_FLAGS= \
    -DPython_EXECUTABLE:FILEPATH="$python" -DPYTHON_EXECUTABLE:FILEPATH="$python" \
    -DCMAKE_CXX_FLAGS_RELEASE='-O1 -DNDEBUG -include cstdint -include algorithm' \
    -DDEPTHAI_ENABLE_BACKWARD=OFF -DDEPTHAI_ENABLE_CURL=OFF -DDEPTHAI_INSTALL=OFF \
    -DDEPTHAI_OPENCV_SUPPORT=OFF -DDEPTHAI_CLANG_FORMAT=OFF -DDEPTHAI_PYTHON_BUILD_DOCSTRINGS=OFF \
    -DXLINK_LIBUSB_SYSTEM=ON -DSPDLOG_BUILD_EXAMPLE=OFF -DCMAKE_BUILD_TYPE=Release
