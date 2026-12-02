from django import forms
from django.utils import timezone
from .models import Terminal, Route, Bus, Trip
from accounts.models import CustomUser


class TerminalForm(forms.ModelForm):
    class Meta:
        model = Terminal
        fields = ['terminal_name', 'city', 'address', 'is_active']
        widgets = {
            'terminal_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Cebu South Bus Terminal'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Cebu City'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., N. Bacalso Ave'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_terminal_name(self):
        return self.cleaned_data['terminal_name'].strip()


class RouteForm(forms.ModelForm):
    class Meta:
        model = Route
        fields = ['origin_terminal', 'destination_terminal', 'route_name', 'distance_km', 'official_fare', 'is_active']
        widgets = {
            'origin_terminal': forms.Select(attrs={'class': 'form-select'}),
            'destination_terminal': forms.Select(attrs={'class': 'form-select'}),
            'route_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Cebu South - Minglanilla'}),
            'distance_km': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': '0.1'}),
            'official_fare': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1.00'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_route_name(self):
        return self.cleaned_data['route_name'].strip()


class BusForm(forms.ModelForm):
    class Meta:
        model = Bus
        fields = ['plate_number', 'status']
        widgets = {
            'plate_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., GXY-1234'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_plate_number(self):
        return self.cleaned_data['plate_number'].strip().upper()


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ['route', 'bus', 'driver', 'departure_datetime', 'status', 'active_ticket_count']
        widgets = {
            'route': forms.Select(attrs={'class': 'form-select'}),
            'bus': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'departure_datetime': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'active_ticket_count': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '40'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['route'].queryset = Route.objects.filter(is_active=True)
        self.fields['bus'].queryset = Bus.objects.filter(status='ACTIVE')
        self.fields['driver'].queryset = CustomUser.objects.filter(role='driver', is_active=True)
        self.fields['departure_datetime'].input_formats = ['%Y-%m-%dT%H:%M']

    def clean_departure_datetime(self):
        dt = self.cleaned_data.get('departure_datetime')
        if dt and not self.instance.pk and dt < timezone.now():
            raise forms.ValidationError("Departure date and time cannot be in the past (BR-20).")
        return dt

    def clean_active_ticket_count(self):
        count = self.cleaned_data.get('active_ticket_count', 0)
        if count is None or count < 0 or count > 40:
            raise forms.ValidationError("Active tickets must be between 0 and 40 (BR-01 / BR-02).")
        return count
