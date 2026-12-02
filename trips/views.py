from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from .models import Terminal, Route, Bus, Trip, AuditLog
from .forms import TerminalForm, RouteForm, BusForm, TripForm


@login_required
def trip_list(request):
    if request.user.role == 'manager':
        trips = Trip.objects.select_related('route', 'bus', 'driver', 'created_by').all()
    else:
        trips = Trip.objects.select_related('route', 'bus', 'driver', 'created_by').filter(driver=request.user)

    audit_logs = AuditLog.objects.select_related('user')[:8] if request.user.role == 'manager' else []
    context = {
        'trips': trips,
        'audit_logs': audit_logs,
        'has_resources': Route.objects.filter(is_active=True).exists() and Bus.objects.filter(status='ACTIVE').exists(),
    }
    return render(request, 'trips/trip_list.html', context)


@login_required
def trip_create(request):
    if request.user.role != 'manager':
        messages.error(request, 'Access denied (BR-09): Only Terminal Managers can schedule trips.')
        return redirect('trip_list')

    if request.method == 'POST':
        form = TripForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                trip = form.save(commit=False)
                trip.created_by = request.user
                trip.save()
                AuditLog.objects.create(
                    user=request.user,
                    action='TRIP_CREATED',
                    entity_name='Trip',
                    entity_id=trip.id,
                    details=f"Scheduled {trip.route.route_name} on bus {trip.bus.plate_number} ({trip.departure_datetime:%Y-%m-%d %H:%M})",
                )
            messages.success(request, f'Trip for {trip.route.route_name} scheduled successfully!')
            return redirect('trip_list')
        messages.error(request, 'Could not schedule trip. Please fix the validation errors below.')
    else:
        form = TripForm()

    return render(request, 'trips/trip_form.html', {'form': form, 'page_title': 'Schedule New Trip', 'is_edit': False})


@login_required
def trip_update(request, pk):
    trip = get_object_or_404(Trip.objects.select_related('route', 'bus', 'driver'), pk=pk)

    if request.user.role != 'manager' and trip.driver_id != request.user.id:
        raise PermissionDenied("You are not authorized to view or modify another driver's trip.")

    if request.method == 'POST':
        if request.user.role == 'driver':
            new_status = request.POST.get('status')
            if new_status in ('SCHEDULED', 'BOARDING', 'DEPARTED'):
                with transaction.atomic():
                    trip.status = new_status
                    trip.save()
                    AuditLog.objects.create(
                        user=request.user,
                        action='TRIP_STATUS_UPDATED',
                        entity_name='Trip',
                        entity_id=trip.id,
                        details=f"Driver updated trip #{trip.id} status to {trip.status}",
                    )
                messages.success(request, f'Trip status updated to {trip.get_status_display()}.')
            else:
                messages.error(request, 'Invalid status selection.')
            return redirect('trip_list')

        form = TripForm(request.POST, instance=trip)
        if form.is_valid():
            with transaction.atomic():
                updated_trip = form.save()
                AuditLog.objects.create(
                    user=request.user,
                    action='TRIP_UPDATED',
                    entity_name='Trip',
                    entity_id=updated_trip.id,
                    details=f"Updated trip #{updated_trip.id} status={updated_trip.status}, tickets={updated_trip.active_ticket_count}/40",
                )
            messages.success(request, 'Trip schedule updated successfully!')
            return redirect('trip_list')
        messages.error(request, 'Update failed. Please review the errors below.')
    else:
        form = TripForm(instance=trip)

    return render(request, 'trips/trip_form.html', {
        'form': form,
        'trip': trip,
        'page_title': f'Update Trip #{trip.id}',
        'is_edit': True,
    })


@login_required
def trip_delete(request, pk):
    if request.user.role != 'manager':
        messages.error(request, 'Access denied (BR-09): Only Terminal Managers can delete trips.')
        return redirect('trip_list')

    trip = get_object_or_404(Trip.objects.select_related('route', 'bus', 'driver'), pk=pk)
    if request.method == 'POST':
        with transaction.atomic():
            trip_desc = str(trip)
            trip_id = trip.id
            trip.delete()
            AuditLog.objects.create(
                user=request.user,
                action='TRIP_DELETED',
                entity_name='Trip',
                entity_id=trip_id,
                details=f"Deleted scheduled trip: {trip_desc}",
            )
        messages.success(request, f'Scheduled trip "{trip_desc}" has been deleted.')
        return redirect('trip_list')

    return render(request, 'trips/trip_confirm_delete.html', {'trip': trip})


@login_required
def setup_resources(request):
    if request.user.role != 'manager':
        messages.error(request, 'Access denied: Terminal Managers only.')
        return redirect('trip_list')

    t_form = TerminalForm()
    r_form = RouteForm()
    b_form = BusForm()

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'terminal':
            t_form = TerminalForm(request.POST)
            if t_form.is_valid():
                t_form.save()
                messages.success(request, 'Terminal added!')
                return redirect('setup_resources')
            messages.error(request, 'Error adding terminal. Check the fields below.')
        elif form_type == 'route':
            r_form = RouteForm(request.POST)
            if r_form.is_valid():
                with transaction.atomic():
                    route = r_form.save()
                    AuditLog.objects.create(
                        user=request.user,
                        action='ROUTE_FARE_CREATED',
                        entity_name='Route',
                        entity_id=route.id,
                        details=f"Created route {route.route_name} with fare ₱{route.official_fare}",
                    )
                messages.success(request, f'Route "{route.route_name}" (₱{route.official_fare}) added!')
                return redirect('setup_resources')
            messages.error(request, 'Error adding route. Check the validation errors below.')
        elif form_type == 'bus':
            b_form = BusForm(request.POST)
            if b_form.is_valid():
                b_form.save()
                messages.success(request, 'Bus added to fleet!')
                return redirect('setup_resources')
            messages.error(request, 'Error adding bus. Check the plate number.')

    context = {
        't_form': t_form,
        'r_form': r_form,
        'b_form': b_form,
        'terminals': Terminal.objects.all(),
        'routes': Route.objects.select_related('origin_terminal', 'destination_terminal').all(),
        'buses': Bus.objects.all(),
    }
    return render(request, 'trips/setup_resources.html', context)
