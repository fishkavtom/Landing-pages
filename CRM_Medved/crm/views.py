from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    AppointmentForm,
    ClientForm,
    EmployeeForm,
    MaterialExpenseForm,
    MaterialForm,
    PaymentForm,
    ServiceForm,
)
from .models import Appointment, Client, Employee, Material, MaterialExpense, Payment, Receipt, Service


TAB_TITLES = {
    'overview': 'Общий дашборд',
    'appointments': 'Записи клиентов',
    'clients': 'Клиентская база',
    'team': 'Сотрудники',
    'services': 'Услуги',
    'finance': 'Чеки',
    'stock': 'Материалы',
    'expenses': 'Расход материалов',
}


CRUD_CONFIG = {
    'client': (Client, ClientForm, 'clients', 'Клиент'),
    'employee': (Employee, EmployeeForm, 'team', 'Сотрудник'),
    'service': (Service, ServiceForm, 'services', 'Услуга'),
    'appointment': (Appointment, AppointmentForm, 'appointments', 'Запись'),
    'payment': (Payment, PaymentForm, 'finance', 'Оплата'),
    'material': (Material, MaterialForm, 'stock', 'Материал'),
    'expense': (MaterialExpense, MaterialExpenseForm, 'expenses', 'Расход материала'),
}


def dashboard(request):
    form_override = None
    if request.method == 'POST':
        form_override = handle_dashboard_post(request)
        if form_override is None:
            entity = request.POST.get('entity', 'appointments')
            section = CRUD_CONFIG.get(entity, (None, None, 'overview', None))[2]
            return redirect(tab_url(section))

    context = build_dashboard_context(request, form_override)
    return render(request, 'crm/dashboard.html', context)


def handle_dashboard_post(request):
    entity = request.POST.get('entity')
    action = request.POST.get('action')
    pk = request.POST.get('pk')

    if entity not in CRUD_CONFIG:
        messages.error(request, 'Неизвестное действие панели.')
        return None

    model, form_class, section, title = CRUD_CONFIG[entity]

    if entity == 'payment' and action == 'refund':
        payment = get_object_or_404(Payment, pk=pk)
        payment.delete()
        messages.success(request, 'Возврат оформлен, чек и оплата аннулированы.')
        return None

    if action == 'delete':
        instance = get_object_or_404(model, pk=pk)
        try:
            if entity == 'expense':
                restore_material_stock(instance)
            instance.delete()
            messages.success(request, f'{title} удален.')
        except ProtectedError:
            messages.error(request, f'{title} связан с другими данными и не может быть удален.')
        except IntegrityError:
            messages.error(request, f'{title} не удалось удалить из-за связей в базе.')
        return None

    previous_expense = MaterialExpense.objects.get(pk=pk) if entity == 'expense' and pk else None
    instance = get_object_or_404(model, pk=pk) if pk else None
    form = form_class(request.POST, instance=instance)
    if form.is_valid():
        saved = form.save(commit=False)
        if entity == 'expense':
            save_material_expense(saved, previous_expense)
        else:
            saved.save()
            form.save_m2m()
        if entity == 'payment':
            ensure_receipt(saved)
        messages.success(request, f'{title} сохранен.')
        return None

    messages.error(request, 'Проверьте поля формы.')
    return {'entity': entity, 'form': form, 'section': section}


def build_dashboard_context(request, form_override=None):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    appointments = Appointment.objects.select_related('client', 'employee', 'service')
    month_appointments = appointments.filter(start_at__date__gte=month_start)
    completed = month_appointments.filter(status=Appointment.Status.COMPLETED)
    refused = month_appointments.filter(status__in=[Appointment.Status.CANCELLED, Appointment.Status.NO_SHOW])
    payments = Payment.objects.select_related('appointment__client', 'appointment__service').filter(paid_at__date__gte=month_start)
    revenue = payments.aggregate(total=Sum('amount'))['total'] or 0
    expense_value = ExpressionWrapper(
        F('quantity') * F('material__unit_cost'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    material_cost = (
        MaterialExpense.objects.filter(used_at__date__gte=month_start)
        .aggregate(total=Sum(expense_value))['total']
        or 0
    )

    employee_stats = (
        Employee.objects.filter(role=Employee.Role.BARBER)
        .annotate(
            completed_count=Count('appointments', filter=Q(appointments__status=Appointment.Status.COMPLETED)),
            revenue=Sum('appointments__payment__amount', filter=Q(appointments__status=Appointment.Status.COMPLETED)),
        )
        .order_by('-completed_count')
    )

    context = {
        'today': today,
        'active_tab': active_tab(request, form_override),
        'active_title': TAB_TITLES.get(active_tab(request, form_override), 'Общий дашборд'),
        'modal_entity': modal_entity(request, form_override),
        'payment_source': payment_source(request),
        'forms': build_forms(request, form_override),
        'messages': messages.get_messages(request),
        'kpis': {
            'clients': Client.objects.count(),
            'completed': completed.count(),
            'revenue': revenue,
            'refused': refused.count(),
            'receipts': Receipt.objects.count(),
            'material_writeoffs': material_cost,
        },
        'appointments': appointments[:80],
        'appointments_today': appointments.filter(start_at__date=today).order_by('start_at'),
        'upcoming': appointments.filter(start_at__gte=timezone.now()).exclude(status=Appointment.Status.CANCELLED)[:8],
        'payments': payments.order_by('-paid_at')[:12],
        'receipts': Receipt.objects.select_related('payment__appointment__client', 'payment__appointment__service').order_by('-payment__paid_at', '-issued_at', '-id')[:12],
        'recent_payments': payments.order_by('-paid_at')[:8],
        'clients': Client.objects.order_by('-total_spent')[:12],
        'client_lookup': list(Client.objects.order_by('full_name').values('full_name', 'phone')),
        'employees': employee_stats,
        'employees_all': Employee.objects.all(),
        'barbers': Employee.objects.filter(role=Employee.Role.BARBER, active=True),
        'services': Service.objects.all(),
        'materials': Material.objects.all(),
        'expenses': MaterialExpense.objects.select_related('appointment__client', 'material')[:12],
        'refused_week': refused.filter(start_at__date__gte=today - timedelta(days=7)).count(),
    }
    return context


def build_forms(request, form_override=None):
    edit_config = {
        'client': ('edit_client', Client, ClientForm),
        'employee': ('edit_employee', Employee, EmployeeForm),
        'service': ('edit_service', Service, ServiceForm),
        'appointment': ('edit_appointment', Appointment, AppointmentForm),
        'payment': ('edit_payment', Payment, PaymentForm),
        'material': ('edit_material', Material, MaterialForm),
        'expense': ('edit_expense', MaterialExpense, MaterialExpenseForm),
    }
    forms = {}
    for entity, (query_key, model, form_class) in edit_config.items():
        if form_override and form_override['entity'] == entity:
            forms[entity] = form_override['form']
            continue
        edit_pk = request.GET.get(query_key)
        instance = get_object_or_404(model, pk=edit_pk) if edit_pk else None
        if entity == 'payment' and not instance:
            forms[entity] = form_class(instance=instance, appointment_id=request.GET.get('pay_appointment'))
        else:
            forms[entity] = form_class(instance=instance)
    return forms


def ensure_receipt(payment):
    receipt, created = Receipt.objects.get_or_create(
        payment=payment,
        defaults={
            'number': f'MD-{payment.pk + 10000}',
            'fiscal_mark': f'FM{payment.pk * 731}',
            'issued_at': payment.paid_at,
        },
    )
    if not created and receipt.issued_at != payment.paid_at:
        receipt.issued_at = payment.paid_at
        receipt.save(update_fields=['issued_at'])


def save_material_expense(expense, previous):
    if previous:
        restore_material_stock(previous)
    expense.save()
    expense.material.stock = max(Decimal('0.00'), expense.material.stock - expense.quantity)
    expense.material.save(update_fields=['stock'])


def restore_material_stock(expense):
    material = expense.material
    material.stock += expense.quantity
    material.save(update_fields=['stock'])


def active_tab(request, form_override=None):
    if form_override:
        return form_override['section']
    return request.GET.get('tab', 'overview')


def modal_entity(request, form_override=None):
    if form_override:
        return form_override['entity']
    if request.GET.get('modal') == 'appointment' or request.GET.get('edit_appointment'):
        return 'appointment'
    if request.GET.get('pay_appointment') or request.GET.get('edit_payment'):
        return 'payment'
    return ''


def payment_source(request):
    appointment_id = request.GET.get('pay_appointment')
    if not appointment_id:
        return None
    return get_object_or_404(
        Appointment.objects.select_related('client', 'employee', 'service'),
        pk=appointment_id,
        status=Appointment.Status.COMPLETED,
    )


def tab_url(section):
    return f'/?tab={section}#tabs'
