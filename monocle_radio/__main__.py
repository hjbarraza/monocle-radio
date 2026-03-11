"""Monocle Radio — terminal radio player for Monocle 24."""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Monocle Radio — terminal player")
    parser.add_argument("--version", action="version", version="monocle-radio v0.2.0")
    parser.parse_args()

    from monocle_radio.app import MonocleApp
    app = MonocleApp()
    app.run()


if __name__ == "__main__":
    main()
