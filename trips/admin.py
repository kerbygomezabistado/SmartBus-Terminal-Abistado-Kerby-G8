from django.contrib import admin
from .models import Terminal, Route, Bus, Trip, AuditLog

admin.site.register(Terminal)
admin.site.register(Route)
admin.site.register(Bus)
admin.site.register(Trip)
admin.site.register(AuditLog)
