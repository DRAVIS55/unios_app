# hostels/management/commands/geocode_hostels.py
from django.core.management.base import BaseCommand
from hostels.models import Hostel
from hostels.maps import map_service

class Command(BaseCommand):
    help = 'Geocode hostel addresses'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Geocode all hostels'
        )
        parser.add_argument(
            '--missing',
            action='store_true',
            help='Geocode only hostels missing coordinates'
        )
    
    def handle(self, *args, **options):
        if options['all']:
            hostels = Hostel.objects.all()
        elif options['missing']:
            hostels = Hostel.objects.filter(latitude__isnull=True) | Hostel.objects.filter(longitude__isnull=True)
        else:
            self.stdout.write(self.style.ERROR('Please specify --all or --missing'))
            return
        
        count = 0
        for hostel in hostels:
            if hostel.address:
                self.stdout.write(f'Geocoding: {hostel.name} - {hostel.address}')
                result = map_service.geocode_address(hostel.address)
                if result:
                    hostel.latitude = result['latitude']
                    hostel.longitude = result['longitude']
                    hostel.geocoded_address = result['display_name']
                    hostel.save()
                    count += 1
                    self.stdout.write(self.style.SUCCESS(f'  ✓ Coordinates: {hostel.latitude}, {hostel.longitude}'))
                else:
                    self.stdout.write(self.style.WARNING(f'  ✗ Failed to geocode'))
        
        self.stdout.write(self.style.SUCCESS(f'Successfully geocoded {count} hostels'))