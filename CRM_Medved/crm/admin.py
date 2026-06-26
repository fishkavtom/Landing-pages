from django.contrib import admin

from .models import (
    Appointment,
    Client,
    Employee,
    Material,
    MaterialExpense,
    Payment,
    Receipt,
    Service,
)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'visits_count', 'total_spent', 'created_at')
    search_fields = ('full_name', 'phone', 'email')


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'role', 'commission_percent', 'active')
    list_filter = ('role', 'active')


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('title', 'duration_minutes', 'price', 'active')
    list_filter = ('active',)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'employee', 'service', 'start_at', 'status')
    list_filter = ('status', 'employee', 'service')
    search_fields = ('client__full_name', 'client__phone', 'employee__full_name')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('appointment', 'amount', 'method', 'paid_at')
    list_filter = ('method',)


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ('number', 'payment', 'fiscal_mark', 'issued_at')
    search_fields = ('number', 'fiscal_mark')


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'stock', 'minimum_stock', 'unit', 'unit_cost')


@admin.register(MaterialExpense)
class MaterialExpenseAdmin(admin.ModelAdmin):
    list_display = ('appointment', 'material', 'quantity', 'used_at')
