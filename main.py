#!/usr/bin/env python3
"""news-image-20261127 entrypoint.

Reads entry.png next to this script, validates the PNG structure and size,
copies its exact bytes to $MAKEFUN_OUTPUT_DIR/entry.png, and verifies the
copy by comparing sha256 digests. Deterministic, stdlib only, no network.
"""

import hashlib
import os
import struct
import sys

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
IEND_TRAILER = b"\x00\x00\x00\x00IEND\xaeB`\x82"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024
OUTPUT_NAME = "entry.png"


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def read_source(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        fail("cannot read %s: %s" % (path, exc))


def ihdr_dimensions(data):
    # PNG layout: 8-byte magic, then chunks of length(4) type(4) data(n) crc(4).
    # The first chunk must be IHDR; its data starts with width(4) and height(4).
    if len(data) < 33:
        fail("file too short to contain an IHDR chunk")
    chunk_type = data[12:16]
    if chunk_type != b"IHDR":
        fail("first chunk is %r, expected IHDR" % chunk_type)
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate(data):
    if not data.startswith(PNG_MAGIC):
        fail("not a PNG file: bad magic bytes")
    if not data.endswith(IEND_TRAILER):
        fail("not a complete PNG: missing IEND trailer")
    if len(data) > MAX_BYTES:
        fail("file is %d bytes, over the %d byte limit" % (len(data), MAX_BYTES))
    width, height = ihdr_dimensions(data)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        fail(
            "image is %dx%d px, larger than the %d px limit"
            % (width, height, MAX_DIMENSION)
        )
    return width, height


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(script_dir, OUTPUT_NAME)
    source = read_source(source_path)
    width, height = validate(source)

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as exc:
        fail("cannot create output directory %s: %s" % (output_dir, exc))

    output_path = os.path.join(output_dir, OUTPUT_NAME)
    try:
        with open(output_path, "wb") as handle:
            handle.write(source)
    except OSError as exc:
        fail("cannot write %s: %s" % (output_path, exc))

    written = read_source(output_path)
    if sha256_hex(written) != sha256_hex(source):
        fail("output sha256 mismatch: copy is not byte-identical")

    print(
        "wrote %s (%dx%d px, %d bytes, sha256 %s)"
        % (output_path, width, height, len(source), sha256_hex(source))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
