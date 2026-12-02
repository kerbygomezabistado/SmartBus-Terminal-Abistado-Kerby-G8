from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings


class Terminal(models.Model):
    terminal_name = models.CharField(max_length=100, unique=True)
    city = models.CharField(max_length=80)
    address = models.CharField(max_length=200, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['terminal_name']

    def __str__(self):
        return f"{self.terminal_name} ({self.city})"


class Route(models.Model):
    origin_terminal = models.ForeignKey(
        Terminal, on_delete=models.PROTECT, related_name='departing_routes'
    )
    destination_terminal = models.ForeignKey(
        Terminal, on_delete=models.PROTECT, related_name='arriving_routes'
    )
    route_name = models.CharField(max_length=120, unique=True)
    distance_km = models.DecimalField(
        max_digits=6,
        decimal_places=1,
        validators=[MinValueValidator(Decimal('0.1'))],
    )
    official_fare = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['route_name']

    def clean(self):
        if self.origin_terminal_id and self.destination_terminal_id:
            if self.origin_terminal_id == self.destination_terminal_id:
                raise ValidationError("Origin and destination terminals must be different (BR-23).")
        if self.official_fare is not None and self.official_fare <= 0:
            raise ValidationError("Official fare must be greater than ₱0.00 (BR-08).")
        if self.distance_km is not None and self.distance_km <= 0:
            raise ValidationError("Distance must be greater than 0 km.")

    def __str__(self):
        return f"{self.route_name} (₱{self.official_fare})"


class Bus(models.Model):
    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('MAINTENANCE', 'Maintenance'),
        ('RETIRED', 'Retired'),
    )
    plate_number = models.CharField(max_length=15, unique=True)
    seat_capacity = models.PositiveSmallIntegerField(
        default=40,
        editable=False,
        validators=[MinValueValidator(40), MaxValueValidator(40)],
    )
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='ACTIVE')

    class Meta:
        ordering = ['plate_number']

    def __str__(self):
        return f"{self.plate_number} ({self.get_status_display()} - {self.seat_capacity} seats)"


class Trip(models.Model):
    STATUS_CHOICES = (
        ('SCHEDULED', 'Scheduled'),
        ('BOARDING', 'Boarding'),
        ('DEPARTED', 'Departed'),
        ('CANCELLED', 'Cancelled'),
    )
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name='trips')
    bus = models.ForeignKey(Bus, on_delete=models.PROTECT, related_name='trips')
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='assigned_trips',
        limit_choices_to={'role': 'driver', 'is_active': True},
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_trips',
    )
    departure_datetime = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='SCHEDULED')
    active_ticket_count = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(40)],
    )
    sales_frozen = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-departure_datetime']
        constraints = [
            models.UniqueConstraint(
                fields=['bus', 'departure_datetime'],
                condition=~Q(status='CANCELLED'),
                name='unique_active_bus_per_departure',
            ),
            models.UniqueConstraint(
                fields=['driver', 'departure_datetime'],
                condition=~Q(status='CANCELLED'),
                name='unique_active_driver_per_departure',
            ),
        ]

    def clean(self):
        if self.bus_id and self.bus.status != 'ACTIVE':
            raise ValidationError("Only ACTIVE buses can be assigned to a trip (BR-22).")
        if self.driver_id and (self.driver.role != 'driver' or not self.driver.is_active):
            raise ValidationError("Only active users with the DRIVER role can be assigned (BR-22).")
        if self.bus_id and self.departure_datetime:
            conflict_bus = Trip.objects.filter(
                bus=self.bus, departure_datetime=self.departure_datetime
            ).exclude(pk=self.pk).exclude(status='CANCELLED')
            if conflict_bus.exists():
                raise ValidationError("This bus is already assigned to another trip at this departure time (BR-21).")
        if self.driver_id and self.departure_datetime:
            conflict_driver = Trip.objects.filter(
                driver=self.driver, departure_datetime=self.departure_datetime
            ).exclude(pk=self.pk).exclude(status='CANCELLED')
            if conflict_driver.exists():
                raise ValidationError("This driver is already assigned to another trip at this departure time (BR-21).")

    def save(self, *args, **kwargs):
        self.sales_frozen = self.active_ticket_count >= 40 or self.status in ('DEPARTED', 'CANCELLED')
        super().save(*args, **kwargs)

    @property
    def remaining_seats(self):
        return max(0, 40 - self.active_ticket_count)

    def __str__(self):
        return f"{self.route.route_name} | {self.departure_datetime:%b %d, %Y %I:%M %p} ({self.bus.plate_number})"


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='audit_logs')
    action = models.CharField(max_length=40)
    entity_name = models.CharField(max_length=30)
    entity_id = models.BigIntegerField()
    details = models.TextField(blank=True, null=True)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-logged_at']

    def __str__(self):
        return f"[{self.logged_at:%Y-%m-%d %H:%M}] {self.user.username} - {self.action}"
