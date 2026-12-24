# Lab 74, Stretch Challenge: two ways to a real GPU

The finished notebook is `colab/lab-74.ipynb`. In [Google Colab](https://colab.research.google.com), choose **File → Upload notebook**, then **Runtime → Change runtime type → T4 GPU**. The file is made of random numbers, so nothing of the data room leaves your computer.

The two ways:

```python
def with_a_side_table():
    with open(PATH, "rb") as file:
        crate = file.read()                    # into main memory
    return cupy.asarray(memoryview(crate))     # and from there to the GPU


def with_kvikio():
    box = cupy.empty(SIZE, dtype=cupy.uint8)   # an empty box, already on the GPU
    with kvikio.CuFile(PATH, "r") as file:
        file.read(box)
    return box
```

And whether the direct way exists:

```bash
!lsmod | grep nvidia_fs || echo "no nvidia_fs driver: GPU Direct Storage can't work here"
```

On one of Colab's T4 machines, it looked like this:

| Way | MB per second |
|---|---|
| read, then copy to the GPU | about 860 |
| KvikIO, 1 thread | about 2,050 |
| KvikIO, 4 threads | about 1,860 |
| KvikIO, 16 threads | about 2,030 |

Now the interesting part. KvikIO was more than twice as fast, and yet it was **not** GPU Direct Storage! The driver `nvidia_fs` isn't there, so KvikIO silently took the ordinary way through main memory (its "compatibility mode"). It was faster because it reuses one box and carries in smaller pieces, just like our "into the same box" on your own computer.

So if somebody shows you a fast number and says "that's GDS", you know what to ask. 😉
