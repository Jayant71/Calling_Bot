import click
from app import create_app
from app.utils.excel_handler import ExcelHandler

app = create_app()

@click.group()
def cli():
    """Management CLI for the recruitment bot"""
    pass

@cli.command()
@click.option('--file', default='data/recruitment_data_clean.xlsx', help='Excel file path')
def import_excel(file):
    """Import candidates from Excel to database"""
    with app.app_context():
        excel_handler = ExcelHandler(file)
        count = excel_handler.import_to_database()
        click.echo(f"✅ Imported {count} candidates to database")

@cli.command()
@click.option('--file', default='data/recruitment_data_clean.xlsx', help='Excel file path')
def stats(file):
    """Show Excel statistics"""
    excel_handler = ExcelHandler(file)
    stats = excel_handler.get_stats()
    
    click.echo(f"📊 Excel Database Statistics")
    click.echo(f"Total candidates: {stats['total_candidates']}")
    click.echo(f"Pending calls: {stats['pending_calls']}")
    click.echo(f"Called today: {stats['called_today']}")
    
    click.echo("\n📈 By Priority:")
    for priority, count in stats['by_priority'].items():
        click.echo(f"  {priority}: {count}")
    
    click.echo("\n📋 By Status:")
    for status, count in stats['by_status'].items():
        click.echo(f"  {status}: {count}")
    
    click.echo("\n🏙️ By City (Top 5):")
    for city, count in stats['by_city'].items():
        click.echo(f"  {city}: {count}")

@cli.command()
@click.option('--name', required=True, help='Candidate name')
@click.option('--phone', required=True, help='Phone number')
@click.option('--email', help='Email address')
@click.option('--city', default='Mumbai', help='City')
@click.option('--language', default='hi', help='Language preference (hi/en)')
@click.option('--priority', default='medium', help='Priority (high/medium/low)')
@click.option('--role', default='telesales', help='Role interest')
def add_candidate(name, phone, email, city, language, priority, role):
    """Add a new candidate to Excel"""
    candidate_data = {
        'name': name,
        'phone': phone,
        'email': email or '',
        'city': city,
        'language_pref': language,
        'priority': priority,
        'role_interest': role,
        'source': 'manual'
    }
    
    excel_handler = ExcelHandler()
    excel_handler.add_candidate(candidate_data)
    click.echo(f"✅ Added candidate: {name} ({phone})")

@cli.command()
@click.option('--file', default='data/recruitment_data_clean.xlsx', help='Excel file path')
def create_sample(file):
    """Create a sample Excel with test data"""
    excel_handler = ExcelHandler(file)
    
    # Sample candidates
    sample_candidates = [
        {
            'name': 'Rahul Sharma',
            'phone': '+919876543210',
            'email': 'rahul@email.com',
            'city': 'Mumbai',
            'language_pref': 'hi',
            'priority': 'high',
            'role_interest': 'telesales',
            'source': 'csv_import'
        },
        {
            'name': 'Priya Singh',
            'phone': '+919876543211',
            'email': 'priya@email.com',
            'city': 'Delhi',
            'language_pref': 'en',
            'priority': 'medium',
            'role_interest': 'business_development',
            'source': 'csv_import'
        },
        {
            'name': 'Amit Kumar',
            'phone': '+919876543212',
            'email': 'amit@email.com',
            'city': 'Bangalore',
            'language_pref': 'hi',
            'priority': 'high',
            'role_interest': 'telesales',
            'source': 'csv_import'
        }
    ]
    
    for candidate in sample_candidates:
        excel_handler.add_candidate(candidate)
    
    click.echo(f"✅ Created sample Excel with {len(sample_candidates)} candidates")

if __name__ == '__main__':
    cli()
