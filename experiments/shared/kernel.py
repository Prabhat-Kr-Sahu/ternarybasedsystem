"""Build and load the fixed-width Windows AVX2 matrix-vector kernel."""
from contextlib import contextmanager
from ctypes import CDLL, c_int, c_void_p
import os
from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory


@contextmanager
def compiled_kernel():
    with TemporaryDirectory() as folder:
        dll = Path(folder) / "trit.dll"
        compiler = which("g++")
        if not compiler:
            raise RuntimeError("MinGW g++ must be on PATH")
        env = os.environ.copy()
        env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
        run([compiler, "-std=c++17", "-O3", "-mavx2", "-shared", "-static-libgcc",
             str(Path(__file__).with_name("trit_matvec.cpp")), "-o", str(dll)], check=True, env=env)
        lib = CDLL(str(dll))
        try:
            lib.matvec.argtypes = [c_int] + [c_void_p] * 4
            lib.matvec.restype = None
            yield lib.matvec
        finally:
            from _ctypes import FreeLibrary
            FreeLibrary(lib._handle)
