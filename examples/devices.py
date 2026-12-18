"""List devices without starting a camera or uploading a pipeline."""

import depthai as dai


def main():
    devices = dai.Device.getAllAvailableDevices()
    print(f"DepthAI {dai.__version__}: {len(devices)} available device(s)")
    for device in devices:
        print(f"{device.getMxId()}  {device.name}  {device.protocol}  {device.state}")


if __name__ == "__main__":
    main()
