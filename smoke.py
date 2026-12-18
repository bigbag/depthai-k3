"""Validate the native bindings. Only --camera opens a connected device."""

import argparse
import time
from importlib.metadata import distributions
from pathlib import Path

import depthai as dai


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", action="store_true", help="require one idle CAM_A color camera")
    args = parser.parse_args()
    # Ignore stale .egg-info in the source checkout when testing an installed wheel.
    installed = distributions(name="depthai", path=[str(Path(dai.__file__).parent)])
    dist = next(installed, None)
    if dist is None:
        raise SystemExit(f"No wheel metadata alongside {dai.__file__}")
    package = dist.version
    if package.split("+")[0] != dai.__version__:
        raise SystemExit(f"Package {package} loaded incompatible extension {dai.__version__}")
    pipe = dai.Pipeline()
    camera = pipe.create(dai.node.ColorCamera)
    camera.setBoardSocket(dai.CameraBoardSocket.CAM_A)
    camera.setPreviewSize(320, 180)
    camera.setInterleaved(False)
    output = pipe.create(dai.node.XLinkOut)
    output.setStreamName("preview")
    camera.preview.link(output.input)
    devices = dai.Device.getAllAvailableDevices()
    print(f"DepthAI {package}: pipeline created, {len(devices)} visible device(s)")
    if not args.camera:
        return
    if len(devices) != 1:
        raise SystemExit("Expected exactly one visible device; check USB access and other users")
    with dai.Device(pipe, devices[0], maxUsbSpeed=dai.UsbSpeed.SUPER) as device:
        queue = device.getOutputQueue("preview", maxSize=2, blocking=False)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = queue.tryGet()
            if frame is None:
                time.sleep(0.01)
                continue
            size = frame.getWidth(), frame.getHeight(), frame.getData().size
            if size != (320, 180, 320 * 180 * 3):
                raise SystemExit("Unexpected CAM_A preview size")
            print("Received a 320x180 color frame over USB")
            return
        raise SystemExit("No preview frame within 10 seconds")


if __name__ == "__main__":
    main()
