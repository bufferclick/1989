import sys
from pathlib import Path
from fields import changed
from trial import make
make(Path(sys.argv[1]),Path(sys.argv[2]),changed)
