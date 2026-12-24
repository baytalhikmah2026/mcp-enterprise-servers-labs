"""How fast do vectors get from the disk to a program? Five ways, one file, one stopwatch.

Run from the project folder:  uv run python scripts/read_paths.py [--size 256] [--threads 1 2 4 8]
The file lies in var/perf/. It's made of random numbers, and you can delete it at any time.
"""
import argparse
import mmap
import os
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from larkspur.perf.stopwatch import measure, this_computer

FILE = Path("var/perf/vectors.bin")
MB = 1_000_000
VECTOR = 768 * 4  # one of our vectors: 768 numbers with 4 bytes each


def make(size: int) -> int:
    """A file full of vectors. Returns its size in bytes."""
    size = size * MB // VECTOR * VECTOR
    if not FILE.exists() or FILE.stat().st_size != size:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(FILE, "wb") as file:
            while (missing := size - file.tell()) > 0:
                file.write(os.urandom(min(missing, 16 * MB)))
            os.fsync(file.fileno())  # really on the disk, and not only on its way
    return size


def forget() -> None:
    """Ask the operating system to clear this file off its desk (Linux only)."""
    with open(FILE, "rb") as file:
        os.posix_fadvise(file.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)


def one_by_one(_: bytearray) -> None:
    """Fetch each vector alone: one trip per vector."""
    with open(FILE, "rb", buffering=0) as file:
        while file.read(VECTOR):
            pass


def in_one_go(_: bytearray) -> None:
    """Everything at once, into new memory."""
    FILE.read_bytes()


def same_box(box: bytearray) -> None:
    """Everything at once, into memory that we already have."""
    with open(FILE, "rb", buffering=0) as file:
        view, done = memoryview(box), 0
        while got := file.readinto(view[done:]):
            done += got


def mapped(box: bytearray) -> None:
    """Let the operating system pretend that the file is memory, and copy from there."""
    with open(FILE, "rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as pages:
        memoryview(box)[:] = pages


def together(threads: int, piece: int = 4 * MB) -> Callable[[bytearray], None]:
    """Several threads, each with its own part of the file."""

    def read(box: bytearray) -> None:
        view = memoryview(box)
        with open(FILE, "rb", buffering=0) as file, ThreadPoolExecutor(threads) as pool:
            jobs = [pool.submit(os.preadv, file.fileno(), [view[at:at + piece]], at) for at in range(0, len(box), piece)]
            if sum(job.result() for job in jobs) != len(box):
                raise OSError("a part of the file is missing")

    return read


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the ways from the disk to a program.")
    parser.add_argument("--size", type=int, default=256, help="size of the file in MB")
    parser.add_argument("--threads", type=int, nargs="+", default=[4])
    parser.add_argument("--piece", type=int, default=4000, help="how much one thread fetches at a time, in KB")
    args = parser.parse_args()
    size = make(args.size)
    box = bytearray(size)
    ways: dict[str, Callable[[bytearray], None]] = {
        "one vector at a time": one_by_one, "in one go": in_one_go, "into the same box": same_box, "mapped": mapped,
    }
    ways |= {f"{n} thread{'s' if n > 1 else ''}": together(n, args.piece * 1000) for n in args.threads}
    can_forget = sys.platform == "linux"

    print(f"{this_computer()}\n{size // VECTOR:,} vectors, {size / MB:.0f} MB. Median of 5 runs, in MB per second.\n")
    print(f"{'':24}{'from the disk':>15}{'from the desk':>15}")
    for name, way in ways.items():
        cold = f"{size / MB / measure(lambda: way(box), before=forget).median:,.0f}" if can_forget else "-"
        way(box)  # now the file lies on the desk
        warm = f"{size / MB / measure(lambda: way(box)).median:,.0f}"
        print(f"{name:24}{cold:>15}{warm:>15}")


if __name__ == "__main__":
    main()
