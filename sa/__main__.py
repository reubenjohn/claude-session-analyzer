import gc
import sys

from .cli import main

# One short-lived run whose parsed records hold no reference cycles: the
# cyclic collector only re-scans them as they are allocated, which was half
# the read's time (D-READ-CACHE). Memory is freed by reference counting.
gc.disable()
sys.exit(main())
