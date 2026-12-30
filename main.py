"""Run one scrape-and-sync job, then exit."""
import sys

from dotenv import load_dotenv

from scraper import scrape
from uploader import sync


def main():
    load_dotenv()
    counts = sync(scrape())
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
