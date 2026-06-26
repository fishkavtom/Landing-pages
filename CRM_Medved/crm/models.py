from decimal import Decimal

from django.db import models
from django.utils import timezone


class Client(models.Model):
    full_name = models.CharField('ФИО', max_length=160)
    phone = models.CharField('Телефон', max_length=32, unique=True)
    email = models.EmailField('Email', blank=True)
    visits_count = models.PositiveIntegerField('Количество визитов', default=0)
    total_spent = models.DecimalField('Потрачено всего', max_digits=12, decimal_places=2, default=0)
    notes = models.TextField('Заметки', blank=True)
    created_at = models.DateTimeField('Добавлен', default=timezone.now)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'клиент'
        verbose_name_plural = 'клиенты'

    def __str__(self):
        return self.full_name


class Employee(models.Model):
    class Role(models.TextChoices):
        BARBER = 'barber', 'Барбер'
        ADMIN = 'admin', 'Администратор'

    full_name = models.CharField('ФИО', max_length=160)
    role = models.CharField('Роль', max_length=32, choices=Role.choices, default=Role.BARBER)
    phone = models.CharField('Телефон', max_length=32, blank=True)
    commission_percent = models.PositiveIntegerField('Комиссия, %', default=35)
    active = models.BooleanField('Активен', default=True)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'сотрудник'
        verbose_name_plural = 'сотрудники'

    def __str__(self):
        return self.full_name


class Service(models.Model):
    title = models.CharField('Название', max_length=120)
    duration_minutes = models.PositiveIntegerField('Длительность, мин')
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    active = models.BooleanField('Активна', default=True)

    class Meta:
        ordering = ['title']
        verbose_name = 'услуга'
        verbose_name_plural = 'услуги'

    def __str__(self):
        return self.title


class Appointment(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'Запланирована'
        COMPLETED = 'completed', 'Клиент пришел'
        CANCELLED = 'cancelled', 'Отказ'
        NO_SHOW = 'no_show', 'Не пришел'

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='appointments', verbose_name='Клиент')
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='appointments', verbose_name='Сотрудник')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='appointments', verbose_name='Услуга')
    start_at = models.DateTimeField('Дата и время')
    status = models.CharField('Статус', max_length=32, choices=Status.choices, default=Status.SCHEDULED)
    comment = models.CharField('Комментарий', max_length=240, blank=True)

    class Meta:
        ordering = ['-start_at']
        verbose_name = 'запись'
        verbose_name_plural = 'записи'

    def __str__(self):
        return f'{self.client} - {self.service} ({self.start_at:%d.%m %H:%M})'

    @property
    def is_paid(self):
        return hasattr(self, 'payment')


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Наличные'
        CARD = 'card', 'Карта'
        TRANSFER = 'transfer', 'Перевод'

    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='payment', verbose_name='Запись')
    amount = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    method = models.CharField('Способ оплаты', max_length=32, choices=Method.choices, default=Method.CARD)
    paid_at = models.DateTimeField('Оплачено', default=timezone.now)

    class Meta:
        ordering = ['-paid_at']
        verbose_name = 'оплата'
        verbose_name_plural = 'оплаты'

    def __str__(self):
        return f'{self.amount} ₽ - {self.appointment.client}'


class Receipt(models.Model):
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name='receipt', verbose_name='Оплата')
    number = models.CharField('Номер чека', max_length=32, unique=True)
    fiscal_mark = models.CharField('Фискальный признак', max_length=64)
    issued_at = models.DateTimeField('Создан', default=timezone.now)

    class Meta:
        ordering = ['-issued_at']
        verbose_name = 'чек'
        verbose_name_plural = 'чеки'

    def __str__(self):
        return self.number


class Material(models.Model):
    title = models.CharField('Материал', max_length=120)
    unit = models.CharField('Ед. изм.', max_length=24, default='шт')
    stock = models.DecimalField('Остаток', max_digits=10, decimal_places=2)
    minimum_stock = models.DecimalField('Минимальный остаток', max_digits=10, decimal_places=2, default=Decimal('1.00'))
    unit_cost = models.DecimalField('Стоимость единицы', max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['title']
        verbose_name = 'материал'
        verbose_name_plural = 'материалы'

    @property
    def is_low(self):
        return self.stock <= self.minimum_stock

    def __str__(self):
        return self.title


class MaterialExpense(models.Model):
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='material_expenses', verbose_name='Запись')
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name='expenses', verbose_name='Материал')
    quantity = models.DecimalField('Количество', max_digits=10, decimal_places=2)
    used_at = models.DateTimeField('Списано', default=timezone.now)

    class Meta:
        ordering = ['-used_at']
        verbose_name = 'расход материала'
        verbose_name_plural = 'расход материалов'

    @property
    def total_cost(self):
        return self.quantity * self.material.unit_cost

    def __str__(self):
        return f'{self.material} - {self.quantity} {self.material.unit}'
