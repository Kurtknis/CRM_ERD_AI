"""Backward-compatible entrypoint for BurgerPOS demo data seeding."""

from seeders.seed import seed


if __name__ == "__main__":
    seed()
