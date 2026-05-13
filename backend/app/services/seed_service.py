class SeedService:
    """Compatibility wrapper for the production-style seeder."""

    @staticmethod
    def seed_all(days=30, clear_existing=False):
        from seeders.seed import seed

        seed()
