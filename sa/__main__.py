import sys

from . import short_lived
from .cli import main

short_lived()
sys.exit(main())
