from datetime import timedelta
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
from accounts.models import CustomUser
from .models import Terminal, Route, Bus, Trip, AuditLog
from .forms import TripForm, RouteForm


class SmartBusHardeningTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.manager = CustomUser.objects.create_user(
            username='manager_test',
            email='manager@smartbus.test',
            password='TestPassword123!',
            role='manager',
        )
        self.driver1 = CustomUser.objects.create_user(
            username='driver_one',
            email='driver1@smartbus.test',
            password='TestPassword123!',
            role='driver',
        )
        self.driver2 = CustomUser.objects.create_user(
            username='driver_two',
            email='driver2@smartbus.test',
            password='TestPassword123!',
            role='driver',
        )

        self.t_south = Terminal.objects.create(terminal_name='Cebu South Terminal', city='Cebu City')
        self.t_carcar = Terminal.objects.create(terminal_name='Carcar Terminal', city='Carcar City')

        self.route = Route.objects.create(
            origin_terminal=self.t_south,
            destination_terminal=self.t_carcar,
            route_name='Cebu South - Carcar',
            distance_km=Decimal('40.5'),
            official_fare=Decimal('85.00'),
        )
        self.bus1 = Bus.objects.create(plate_number='GXY-1001', status='ACTIVE')
        self.bus2 = Bus.objects.create(plate_number='GXY-1002', status='ACTIVE')
        self.future_time = timezone.localtime(timezone.now()) + timedelta(hours=3)

        self.trip = Trip.objects.create(
            route=self.route,
            bus=self.bus1,
            driver=self.driver1,
            created_by=self.manager,
            departure_datetime=self.future_time,
            status='SCHEDULED',
            active_ticket_count=10,
        )

    def test_unauthenticated_user_redirected_from_trip_list(self):
        response = self.client.get(reverse('trip_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_driver_blocked_from_creating_trip(self):
        self.client.login(username='driver_one', password='TestPassword123!')
        response = self.client.get(reverse('trip_create'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('trip_list'))

    def test_manager_can_create_valid_trip_and_audit_log(self):
        self.client.login(username='manager_test', password='TestPassword123!')
        new_time = (timezone.localtime(timezone.now()) + timedelta(hours=5)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('trip_create'), {
            'route': self.route.id,
            'bus': self.bus2.id,
            'driver': self.driver2.id,
            'departure_datetime': new_time,
            'status': 'SCHEDULED',
            'active_ticket_count': 0,
        })
        self.assertRedirects(response, reverse('trip_list'))
        self.assertEqual(Trip.objects.count(), 2)
        self.assertTrue(AuditLog.objects.filter(action='TRIP_CREATED').exists())

    def test_past_departure_datetime_rejected(self):
        past_time = (timezone.localtime(timezone.now()) - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
        form = TripForm(data={
            'route': self.route.id,
            'bus': self.bus2.id,
            'driver': self.driver2.id,
            'departure_datetime': past_time,
            'status': 'SCHEDULED',
            'active_ticket_count': 0,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('departure_datetime', form.errors)

    def test_double_booking_bus_rejected(self):
        duplicate_trip = Trip(
            route=self.route,
            bus=self.bus1,
            driver=self.driver2,
            created_by=self.manager,
            departure_datetime=self.future_time,
            status='SCHEDULED',
        )
        with self.assertRaises(ValidationError):
            duplicate_trip.full_clean()

    def test_double_booking_driver_rejected(self):
        duplicate_trip = Trip(
            route=self.route,
            bus=self.bus2,
            driver=self.driver1,
            created_by=self.manager,
            departure_datetime=self.future_time,
            status='SCHEDULED',
        )
        with self.assertRaises(ValidationError):
            duplicate_trip.full_clean()

    def test_route_same_origin_and_destination_rejected(self):
        form = RouteForm(data={
            'origin_terminal': self.t_south.id,
            'destination_terminal': self.t_south.id,
            'route_name': 'Invalid Loop Route',
            'distance_km': '10.0',
            'official_fare': '50.00',
            'is_active': True,
        })
        self.assertFalse(form.is_valid())

    def test_capacity_freeze_at_40_tickets(self):
        self.trip.active_ticket_count = 40
        self.trip.save()
        self.trip.refresh_from_db()
        self.assertTrue(self.trip.sales_frozen)
        self.assertEqual(self.trip.remaining_seats, 0)

    def test_driver_cannot_access_another_drivers_trip(self):
        self.client.login(username='driver_two', password='TestPassword123!')
        response = self.client.get(reverse('trip_update', args=[self.trip.id]))
        self.assertEqual(response.status_code, 403)

    def test_assigned_driver_can_update_status_but_cannot_delete(self):
        self.client.login(username='driver_one', password='TestPassword123!')
        post_res = self.client.post(reverse('trip_update', args=[self.trip.id]), {'status': 'BOARDING'})
        self.assertRedirects(post_res, reverse('trip_list'))
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.status, 'BOARDING')

        del_res = self.client.post(reverse('trip_delete', args=[self.trip.id]))
        self.assertRedirects(del_res, reverse('trip_list'))
        self.assertTrue(Trip.objects.filter(id=self.trip.id).exists())
