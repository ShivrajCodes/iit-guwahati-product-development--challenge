from django.core.management.base import BaseCommand
import pandas as pd
from core.models import Entity, CardSwipe, WifiLog, etc.

class Command(BaseCommand):
    help = 'Load CSV data into SQLite database'
    
    def handle(self, *args, **options):
        # Load entities
        entities_df = pd.read_csv('data/processed/entities.csv')
        for _, row in entities_df.iterrows():
            Entity.objects.update_or_create(
                student_id=row['student_id'],
                defaults={
                    'name': row['name'],
                    'email': row['email'],
                    'card_id': row['card_id'],
                    'face_id': row['face_id'],
                    'department': row['department'],
                    'entity_type': row['entity_type'],
                }
            )
        
        card_swipes_df = pd.read_csv('data/processed/card_swipes.csv')
        for _, row in card_swipes_df.iterrows():
            entity = Entity.objects.get(student_id=row['student_id'])
            CardSwipe.objects.create(
                entity=entity,
                card_id=row['card_id'],
                location=row['location'],
                timestamp=row['timestamp']
            )

        # Load WiFi logs
        wifi_logs_df = pd.read_csv('data/processed/wifi_logs.csv')
        for _, row in wifi_logs_df.iterrows():
            entity = Entity.objects.get(student_id=row['student_id'])
            WifiLog.objects.create(
                entity=entity,
                device_hash=row['device_hash'],
                ap_id=row['ap_id'],
                location=row['location'],
                timestamp=row['timestamp']
            )

        self.stdout.write(self.style.SUCCESS('Data loaded successfully'))