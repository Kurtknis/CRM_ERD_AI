import click
from flask.cli import with_appcontext
from app.services.seed_service import SeedService


@click.command('seed-data')
@click.option('--days', default=90, help='Number of historical days to generate.')
@click.option('--reset', is_flag=True, help='Drop all tables before seeding.')
@with_appcontext
def seed_data(days, reset):
    """
    Seed the BurgerPOS database with realistic fake business data.

    Examples:
        flask seed-data              # Seed 90 days of data
        flask seed-data --days 30    # Seed 30 days of data
        flask seed-data --reset      # Clear all data and re-seed 90 days
    """
    if reset:
        click.echo('Resetting database...')

    SeedService.seed_all(days=days, clear_existing=reset)
    click.echo('Database seeding completed successfully.')
