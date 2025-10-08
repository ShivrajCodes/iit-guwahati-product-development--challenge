"""
core/models.py
Complete database models for Campus Security System
"""

from django.db import models
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField
import json


class Entity(models.Model):
    """
    Master entity table (Students/Staff)
    Unified profile with all identifiers
    """
    ENTITY_TYPES = (
        ('student', 'Student'),
        ('staff', 'Staff'),
        ('visitor', 'Visitor'),
    )
    
    # Primary identifiers
    student_id = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    
    # Secondary identifiers
    card_id = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    face_id = models.CharField(max_length=50, null=True, blank=True)
    device_hash = models.CharField(max_length=100, null=True, blank=True)
    
    # Profile info
    entity_type = models.CharField(max_length=20, choices=ENTITY_TYPES, default='student')
    department = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, null=True, blank=True)
    
    # Resolution metadata
    alternate_names = models.JSONField(default=list, blank=True)  # Name variants
    linked_identifiers = models.JSONField(default=dict, blank=True)  # Other IDs
    resolution_confidence = models.FloatField(default=1.0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'entities'
        ordering = ['name']
        indexes = [
            models.Index(fields=['student_id', 'name']),
            models.Index(fields=['email']),
            models.Index(fields=['last_activity']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.student_id})"
    
    def get_all_identifiers(self):
        """Return all identifiers for this entity"""
        return {
            'student_id': self.student_id,
            'email': self.email,
            'card_id': self.card_id,
            'face_id': self.face_id,
            'device_hash': self.device_hash,
            **self.linked_identifiers
        }


class CardSwipe(models.Model):
    """
    Card swipe/access events
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='card_swipes')
    card_id = models.CharField(max_length=50, db_index=True)
    location_id = models.CharField(max_length=50)
    location_name = models.CharField(max_length=200)
    timestamp = models.DateTimeField(db_index=True)
    
    # Access details
    access_granted = models.BooleanField(default=True)
    entry_type = models.CharField(max_length=20, default='entry')  # entry/exit
    
    class Meta:
        db_table = 'card_swipes'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['entity', '-timestamp']),
            models.Index(fields=['location_id', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.entity.name} at {self.location_name} ({self.timestamp})"


class WifiLog(models.Model):
    """
    WiFi association logs
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='wifi_logs')
    device_hash = models.CharField(max_length=100, db_index=True)
    mac_address = models.CharField(max_length=17, null=True, blank=True)
    
    ap_id = models.CharField(max_length=50)
    ap_name = models.CharField(max_length=100)
    location_name = models.CharField(max_length=200)
    
    timestamp = models.DateTimeField(db_index=True)
    signal_strength = models.IntegerField(null=True, blank=True)  # dBm
    connection_duration = models.IntegerField(null=True, blank=True)  # seconds
    
    class Meta:
        db_table = 'wifi_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['entity', '-timestamp']),
            models.Index(fields=['device_hash', 'timestamp']),
        ]


class CCTVDetection(models.Model):
    """
    CCTV face detection events
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='cctv_detections')
    face_id = models.CharField(max_length=50)
    
    camera_id = models.CharField(max_length=50)
    frame_id = models.CharField(max_length=100)
    location_name = models.CharField(max_length=200)
    
    timestamp = models.DateTimeField(db_index=True)
    confidence = models.FloatField()  # 0.0 to 1.0
    
    # Face detection details
    bounding_box = models.JSONField(null=True, blank=True)  # {x, y, width, height}
    face_quality = models.FloatField(null=True, blank=True)
    
    class Meta:
        db_table = 'cctv_detections'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['entity', '-timestamp']),
            models.Index(fields=['camera_id', 'timestamp']),
        ]


class FaceEmbedding(models.Model):
    """
    Face embeddings for recognition
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='face_embeddings')
    face_id = models.CharField(max_length=50, unique=True)
    
    embedding_vector = models.JSONField()  # Store as list of floats
    embedding_model = models.CharField(max_length=50, default='facenet')
    
    source_image = models.CharField(max_length=200, null=True, blank=True)
    quality_score = models.FloatField(default=1.0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'face_embeddings'


class LibraryCheckout(models.Model):
    """
    Library checkout/return events
    """
    ACTIONS = (
        ('checkout', 'Checkout'),
        ('return', 'Return'),
        ('renew', 'Renew'),
    )
    
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='library_activities')
    
    book_id = models.CharField(max_length=100)
    book_title = models.CharField(max_length=300, null=True, blank=True)
    isbn = models.CharField(max_length=20, null=True, blank=True)
    
    action = models.CharField(max_length=20, choices=ACTIONS)
    timestamp = models.DateTimeField(db_index=True)
    
    due_date = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'library_checkouts'
        ordering = ['-timestamp']


class LabBooking(models.Model):
    """
    Lab/Room booking events
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='lab_bookings')
    
    room_id = models.CharField(max_length=50)
    room_name = models.CharField(max_length=200)
    lab_type = models.CharField(max_length=100, null=True, blank=True)
    
    booking_start = models.DateTimeField(db_index=True)
    booking_end = models.DateTimeField()
    duration_minutes = models.IntegerField()
    
    purpose = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default='confirmed')  # confirmed/cancelled/completed
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'lab_bookings'
        ordering = ['-booking_start']


class FreeTextNote(models.Model):
    """
    Free-text notes (helpdesk, RSVPs, etc.)
    """
    NOTE_TYPES = (
        ('helpdesk', 'Helpdesk Ticket'),
        ('rsvp', 'RSVP'),
        ('incident', 'Incident Report'),
        ('other', 'Other'),
    )
    
    note_id = models.CharField(max_length=50, unique=True)
    note_type = models.CharField(max_length=50, choices=NOTE_TYPES)
    
    text_content = models.TextField()
    timestamp = models.DateTimeField(db_index=True)
    
    # Entity resolution from text
    mentioned_entities = models.ManyToManyField(Entity, related_name='text_mentions', blank=True)
    extracted_entities = models.JSONField(null=True, blank=True)  # NER results
    extracted_locations = models.JSONField(null=True, blank=True)
    
    # Processing metadata
    processed = models.BooleanField(default=False)
    confidence = models.FloatField(default=0.0)
    
    class Meta:
        db_table = 'free_text_notes'
        ordering = ['-timestamp']


class ActivityLog(models.Model):
    """
    Unified activity log (aggregates all sources)
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='activities')
    
    activity_type = models.CharField(max_length=50)  # swipe, wifi, cctv, library, booking
    source = models.CharField(max_length=50)  # data source
    
    location = models.CharField(max_length=200)
    timestamp = models.DateTimeField(db_index=True)
    
    # Unified data payload
    data = models.JSONField()
    
    # Fusion metadata
    confidence = models.FloatField(default=1.0)
    source_weight = models.FloatField(default=1.0)
    
    class Meta:
        db_table = 'activity_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['entity', '-timestamp']),
            models.Index(fields=['activity_type', 'timestamp']),
        ]


class Alert(models.Model):
    """
    Security alerts
    """
    SEVERITY_LEVELS = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    )
    
    ALERT_TYPES = (
        ('inactivity', 'Inactivity Alert'),
        ('anomaly', 'Anomalous Behavior'),
        ('unauthorized', 'Unauthorized Access'),
        ('pattern', 'Unusual Pattern'),
    )
    
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='alerts')
    
    alert_type = models.CharField(max_length=50, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS)
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Alert details
    last_seen_timestamp = models.DateTimeField(null=True, blank=True)
    last_seen_location = models.CharField(max_length=200, null=True, blank=True)
    hours_inactive = models.FloatField(null=True, blank=True)
    
    # Alert metadata
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.CharField(max_length=100, null=True, blank=True)
    resolution_notes = models.TextField(null=True, blank=True)
    
    class Meta:
        db_table = 'alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['resolved', '-created_at']),
            models.Index(fields=['entity', 'severity']),
        ]
    
    def __str__(self):
        return f"{self.get_severity_display()} - {self.title}"


class PredictionLog(models.Model):
    """
    Log of location predictions
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name='predictions')
    
    predicted_location = models.CharField(max_length=200)
    confidence = models.FloatField()
    
    # Prediction reasoning
    reasoning = models.TextField()
    features_used = models.JSONField()
    
    # Ground truth (if available later)
    actual_location = models.CharField(max_length=200, null=True, blank=True)
    prediction_correct = models.BooleanField(null=True, blank=True)
    
    prediction_timestamp = models.DateTimeField(auto_now_add=True)
    target_timestamp = models.DateTimeField()  # Time being predicted for
    
    class Meta:
        db_table = 'prediction_logs'
        ordering = ['-prediction_timestamp']


class EntityResolutionLog(models.Model):
    """
    Log entity resolution operations for debugging
    """
    query = models.CharField(max_length=200)
    query_type = models.CharField(max_length=50)  # name, email, card_id, etc.
    
    resolved_entity = models.ForeignKey(Entity, on_delete=models.SET_NULL, null=True)
    confidence = models.FloatField()
    
    candidates_count = models.IntegerField()
    candidates = models.JSONField()  # List of candidate matches
    
    resolution_method = models.CharField(max_length=100)
    resolution_time_ms = models.FloatField()
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'entity_resolution_logs'
        ordering = ['-timestamp']