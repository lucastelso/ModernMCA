"""Entry point of the executables (PyInstaller): the same as `python -m modernmca`."""
import multiprocessing
import sys

from modernmca.__main__ import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
