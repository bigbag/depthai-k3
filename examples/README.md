# Using DepthAI v2 on Linux riscv64

[Build and install the package](../README.md#build-on-linux-riscv64) first. Run the commands from the project root. The examples ship in the source archive, not as commands installed by the wheel. They only need `depthai` and NumPy. No display server is required.

## 1. Try the bindings without a camera

```sh
.venv/bin/python examples/frames.py
.venv/bin/python examples/capture.py photo.jpg --dry-run
.venv/bin/python examples/capture.py clip.h264 --dry-run
```

[frames.py](frames.py) creates a 320×180 grayscale image. The full frame has mean intensity 197.5; the dark rectangle has mean 40.0. `setFrame()` copies the pixels. Set the width, height and type separately so `getFrame()` knows how to interpret them. For `GRAY8`, the result is a `(height, width)` NumPy view. Use `getFrame(copy=True)` for an independent array. This is different from `getCvFrame()`, which needs the Python `cv2` module.

The dry runs construct and serialize actual SDK graphs without starting a device or writing files. They check the host bindings, not the sensor, firmware or USB connection.

## 2. Select a camera

```sh
.venv/bin/python examples/devices.py
.venv/bin/python smoke.py --camera
```

[devices.py](devices.py) prints each available device's MXID, name, protocol and state. It does not start a pipeline. With one idle camera, `smoke.py --camera` checks a 320×180 color preview without saving it. If several cameras are connected, skip that single-camera test and select one explicitly in [capture.py](capture.py):

```sh
.venv/bin/python examples/capture.py photo.jpg --mxid YOUR_MXID
```

## 3. Save a photo or a short recording

Use a device with a 1080p-capable color sensor on `CAM_A`, such as a megaAI. Choose a new filename; existing files are never overwritten.

```sh
.venv/bin/python examples/capture.py photo.jpg
.venv/bin/python examples/capture.py clip.h264
```

The camera supplies a 1280×720 video stream at 30 FPS. `VideoEncoder` on Myriad X compresses it before `XLinkOut` sends the bytes to the host. JPEG mode skips the first 30 frames for exposure adjustment and saves one MJPEG packet. Video mode writes 150 consecutive H.264 packets starting with the first one. The blocking queue preserves packet order instead of discarding old frames when the host is slow. A ten-second wait without a packet stops capture; an interrupted file may be incomplete.

The `.h264` file is a raw stream, not an MP4. To put it in a container without re-encoding, use FFmpeg (optional):

```sh
ffmpeg -n -framerate 30 -i clip.h264 -c:v copy clip.mp4
```

## Troubleshooting

- **Zero devices:** check the USB data cable, power and [udev rules](../README.md#usb-check). The USB product ID changes when firmware starts. Close other camera clients before retrying.
- **Import fails:** run `.venv/bin/python -c 'import depthai as dai; print(dai.__version__, dai.__file__)'`. The extension must match this interpreter and the host libraries. Rebuild on the target system if necessary.
- **Need raw frames for analysis:** use the `camera.preview` link in [smoke.py](../smoke.py). An encoder's `getData()` returns compressed bytes, not a pixel array. Do not reshape H.264 or JPEG packets into image dimensions.
