"""Save a JPEG or a five-second H.264 stream from a CAM_A color camera."""

import argparse
import time
from pathlib import Path

import depthai as dai

FPS = 30


def pipeline(video):
    graph = dai.Pipeline()
    camera = graph.create(dai.node.ColorCamera)
    camera.setBoardSocket(dai.CameraBoardSocket.CAM_A)
    camera.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P)
    camera.setVideoSize(1280, 720)
    camera.setFps(FPS)

    encoder = graph.create(dai.node.VideoEncoder)
    profile = dai.VideoEncoderProperties.Profile
    encoder.setDefaultProfilePreset(FPS, profile.H264_MAIN if video else profile.MJPEG)
    if video:
        encoder.setNumBFrames(0)
        encoder.setKeyframeFrequency(FPS)
    camera.video.link(encoder.input)

    output = graph.create(dai.node.XLinkOut)
    output.setStreamName("encoded")
    encoder.bitstream.link(output.input)
    return graph


def next_packet(queue):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        packet = queue.tryGet()
        if packet is not None:
            return packet
        time.sleep(0.005)
    raise SystemExit("No encoded packet for 10 seconds; check the camera and USB connection")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new .jpg or .h264 file")
    parser.add_argument("--mxid", help="device ID from examples/devices.py")
    parser.add_argument("--dry-run", action="store_true", help="serialize the graph without USB")
    args = parser.parse_args()
    suffix = args.output.suffix.lower()
    if suffix not in (".jpg", ".h264"):
        parser.error("use .jpg for a photo or .h264 for video")
    video = suffix == ".h264"
    graph = pipeline(video)
    if args.dry_run:
        graph.serializeToJson()
        print(f"CAM_A -> {'H.264' if video else 'MJPEG'} -> XLinkOut: graph serialized")
        return

    devices = dai.Device.getAllAvailableDevices()
    if args.mxid is not None:
        devices = [d for d in devices if d.getMxId() == args.mxid]
    if not devices:
        raise SystemExit("No matching device; check examples/devices.py and USB permissions")
    if len(devices) > 1:
        parser.error("multiple cameras available; select one with --mxid")

    with dai.Device(graph, devices[0], maxUsbSpeed=dai.UsbSpeed.SUPER) as device:
        # Keep all H.264 packets: dropping references can corrupt later frames.
        queue = device.getOutputQueue("encoded", maxSize=8, blocking=True)
        if not video:
            for _ in range(FPS):  # Allow auto-exposure to settle before the photo.
                next_packet(queue)
        with args.output.open("xb") as stream:
            for _ in range(5 * FPS if video else 1):
                stream.write(next_packet(queue).getData())
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
