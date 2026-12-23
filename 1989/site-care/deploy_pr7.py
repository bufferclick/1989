"""Historical PR 7 entry point; subsequent editions require a different ticket and locked PR."""
import argparse
from reviewed_pages import run
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['ticket','preview','live']);run(p.parse_args().mode,7)
