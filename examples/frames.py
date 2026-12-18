"""Read a region of an 8-bit grayscale frame without USB or OpenCV."""

import depthai as dai
import numpy as np


def main():
    # A dark rectangle on a light background, in row (y), column (x) order.
    pixels = np.full((180, 320), 220, dtype=np.uint8)
    pixels[60:120, 100:220] = 40

    frame = dai.ImgFrame()
    frame.setType(dai.ImgFrame.Type.GRAY8)
    frame.setWidth(pixels.shape[1])
    frame.setHeight(pixels.shape[0])
    frame.setFrame(pixels)

    # A GRAY8 packet from a device queue can be read in exactly the same way.
    view = frame.getFrame()
    region = view[60:120, 100:220]
    print(
        f"{view.shape} {view.dtype}: frame mean {view.mean():.1f}, region mean {region.mean():.1f}"
    )


if __name__ == "__main__":
    main()
