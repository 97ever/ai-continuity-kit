"""Count whitespace-separated words in the command-line arguments."""
import sys


def count(text):
    return len(text.split())


if __name__ == "__main__":
    print(count(" ".join(sys.argv[1:])))
