from datetime import datetime, time, timedelta
from decimal import Decimal
from itertools import cycle

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from crm.models import (
    Appointment,
    Client,
    Employee,
    Material,
    MaterialExpense,
    Payment,
    Receipt,
    Service,
)


class Command(BaseCommand):
    help = 'Заполняет CRM барбершопа Медведь начальными данными.'

    @transaction.atomic
    def handle(self, *args, **options):
        Receipt.objects.all().delete()
        Payment.objects.all().delete()
        MaterialExpense.objects.all().delete()
        Appointment.objects.all().delete()
        Material.objects.all().delete()
        Service.objects.all().delete()
        Employee.objects.all().delete()
        Client.objects.all().delete()

        services = [
            Service.objects.create(title='Мужская стрижка', duration_minutes=50, price=Decimal('2200')),
            Service.objects.create(title='Стрижка + борода', duration_minutes=80, price=Decimal('3400')),
            Service.objects.create(title='Королевское бритье', duration_minutes=45, price=Decimal('1900')),
            Service.objects.create(title='Камуфляж седины', duration_minutes=35, price=Decimal('1600')),
            Service.objects.create(title='Детская стрижка', duration_minutes=40, price=Decimal('1500')),
        ]

        employees = [
            Employee.objects.create(full_name='Дмитрий Волков', role=Employee.Role.BARBER, phone='+7 999 210-11-01', commission_percent=40),
            Employee.objects.create(full_name='Артем Ковалев', role=Employee.Role.BARBER, phone='+7 999 210-11-02', commission_percent=37),
            Employee.objects.create(full_name='Илья Громов', role=Employee.Role.BARBER, phone='+7 999 210-11-03', commission_percent=35),
            Employee.objects.create(full_name='Никита Серов', role=Employee.Role.BARBER, phone='+7 999 210-11-04', commission_percent=36),
            Employee.objects.create(full_name='Егор Степанов', role=Employee.Role.BARBER, phone='+7 999 210-11-05', commission_percent=34),
            Employee.objects.create(full_name='Мария Орлова', role=Employee.Role.ADMIN, phone='+7 999 210-11-06', commission_percent=0),
        ]
        barbers = [employee for employee in employees if employee.role == Employee.Role.BARBER]

        clients = [
            Client.objects.create(full_name='Алексей Морозов', phone='+7 921 430-20-10', email='morozov@example.com', notes='Любит короткие виски, запись по пятницам.'),
            Client.objects.create(full_name='Кирилл Лебедев', phone='+7 921 430-20-11', email='lebedev@example.com', notes='Постоянный клиент, борода раз в месяц.'),
            Client.objects.create(full_name='Роман Соколов', phone='+7 921 430-20-12', email='sokolov@example.com'),
            Client.objects.create(full_name='Павел Андреев', phone='+7 921 430-20-13', email='andreev@example.com'),
            Client.objects.create(full_name='Максим Кузнецов', phone='+7 921 430-20-14', email='kuznetsov@example.com'),
            Client.objects.create(full_name='Иван Беляев', phone='+7 921 430-20-15', email='belyaev@example.com'),
            Client.objects.create(full_name='Сергей Захаров', phone='+7 921 430-20-16', email='zakharov@example.com'),
            Client.objects.create(full_name='Антон Миронов', phone='+7 921 430-20-17', email='mironov@example.com'),
            Client.objects.create(full_name='Владислав Егоров', phone='+7 921 430-20-18', email='egorov@example.com'),
            Client.objects.create(full_name='Олег Федоров', phone='+7 921 430-20-19', email='fedorov@example.com'),
        ]

        materials = [
            Material.objects.create(title='Паста для укладки Uppercut', unit='бан.', stock=Decimal('8'), minimum_stock=Decimal('3'), unit_cost=Decimal('740')),
            Material.objects.create(title='Шампунь American Crew', unit='л', stock=Decimal('4.5'), minimum_stock=Decimal('2'), unit_cost=Decimal('980')),
            Material.objects.create(title='Лезвия Feather', unit='уп.', stock=Decimal('12'), minimum_stock=Decimal('4'), unit_cost=Decimal('520')),
            Material.objects.create(title='Одноразовые полотенца', unit='уп.', stock=Decimal('6'), minimum_stock=Decimal('5'), unit_cost=Decimal('430')),
            Material.objects.create(title='Камуфляжный краситель', unit='тюб.', stock=Decimal('2'), minimum_stock=Decimal('3'), unit_cost=Decimal('890')),
            Material.objects.create(title='Масло для бороды', unit='фл.', stock=Decimal('5'), minimum_stock=Decimal('2'), unit_cost=Decimal('640')),
        ]

        statuses = [
            Appointment.Status.COMPLETED,
            Appointment.Status.COMPLETED,
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
            Appointment.Status.NO_SHOW,
            Appointment.Status.SCHEDULED,
        ]
        service_cycle = cycle(services)
        barber_cycle = cycle(barbers)
        client_cycle = cycle(clients)
        material_cycle = cycle(materials)
        today = timezone.localdate()
        receipt_index = 1001

        for day_offset in range(-18, 9):
            for slot, hour in enumerate([10, 12, 14, 16, 18]):
                status = statuses[(day_offset + slot) % len(statuses)]
                if day_offset > 0:
                    status = Appointment.Status.SCHEDULED
                if day_offset == 0 and hour < 16:
                    status = Appointment.Status.COMPLETED
                if day_offset == 0 and hour >= 16:
                    status = Appointment.Status.SCHEDULED

                appointment_date = today + timedelta(days=day_offset)
                start_at = timezone.make_aware(datetime.combine(appointment_date, time(hour=hour, minute=slot * 5)))
                client = next(client_cycle)
                service = next(service_cycle)
                appointment = Appointment.objects.create(
                    client=client,
                    employee=next(barber_cycle),
                    service=service,
                    start_at=start_at,
                    status=status,
                    comment='Первичная запись.',
                )

                should_create_payment = not (day_offset == 0 and hour == 14) and not (day_offset == -1 and hour == 18)
                if status == Appointment.Status.COMPLETED and should_create_payment:
                    payment = Payment.objects.create(
                        appointment=appointment,
                        amount=service.price,
                        method=[Payment.Method.CARD, Payment.Method.CASH, Payment.Method.TRANSFER][receipt_index % 3],
                        paid_at=start_at + timedelta(minutes=service.duration_minutes),
                    )
                    Receipt.objects.create(
                        payment=payment,
                        number=f'MD-{receipt_index}',
                        fiscal_mark=f'FM{receipt_index * 731}',
                        issued_at=payment.paid_at,
                    )
                    receipt_index += 1

                    material = next(material_cycle)
                    quantity = Decimal('0.20') if material.unit in ['л', 'тюб.', 'фл.'] else Decimal('1')
                    MaterialExpense.objects.create(
                        appointment=appointment,
                        material=material,
                        quantity=quantity,
                        used_at=payment.paid_at,
                    )
                    material.stock = max(Decimal('0'), material.stock - quantity)
                    material.save(update_fields=['stock'])

                    client.visits_count += 1
                    client.total_spent += service.price
                    client.save(update_fields=['visits_count', 'total_spent'])
                elif status == Appointment.Status.COMPLETED:
                    client.visits_count += 1
                    client.save(update_fields=['visits_count'])

        self.stdout.write(self.style.SUCCESS('CRM Медведь заполнена начальными данными.'))
