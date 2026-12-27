import os
import sys
import struct
import tempfile

def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)

def main():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artwork.png")
    dest = os.environ.get("OUTPUT_PATH", "/output/entry.png")

    if not os.path.isfile(src):
        fail("error: source file not found: %s" % src)

    size = os.path.getsize(src)
    if size > 1048576:
        fail("error: source file too large: %d bytes (max 1048576)" % size)

    with open(src, "rb") as f:
        data = f.read()

    if len(data) == 0:
        fail("error: source file is empty")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("error: not a valid PNG file")
    if b"IHDR" not in data or b"IDAT" not in data or b"IEND" not in data:
        fail("error: missing required PNG chunks (IHDR, IDAT, IEND)")
    if data.count(b"IEND") != 1:
        fail("error: more than one IEND chunk (possible truncated file)")
    iend_pos = data.index(b"IEND")
    idat_pos = data.rfind(b"IDAT")
    if idat_pos == -1 or iend_pos <= idat_pos:
        fail("error: IEND must occur after IDAT chunk (truncated file)")


    w = struct.unpack(">I", data[16:20])[0]
    h = struct.unpack(">I", data[20:24])[0]
    if not (1 <= w <= 1024) or not (1 <= h <= 1024):
        fail("error: invalid PNG dimensions: %dx%d (each must be between 1 and 1024)" % (w, h))

    parent = os.path.dirname(os.path.abspath(dest))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)

    fd, tmp = tempfile.mkstemp(dir=parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out, open(src, "rb") as inp:
            while True:
                chunk = inp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

    print("destination: %s" % dest)
    print("dimensions: %dx%d" % (w, h))
    print("byte size: %d" % size)

if __name__ == "__main__":
    main()
