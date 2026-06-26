import django.db.models.deletion
import django.utils.timezone
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('full_name', models.CharField(max_length=160, verbose_name='ФИО')),
                ('phone', models.CharField(max_length=32, unique=True, verbose_name='Телефон')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='Email')),
                ('visits_count', models.PositiveIntegerField(default=0, verbose_name='Количество визитов')),
                ('total_spent', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Потрачено всего')),
                ('notes', models.TextField(blank=True, verbose_name='Заметки')),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Добавлен')),
            ],
            options={
                'verbose_name': 'клиент',
                'verbose_name_plural': 'клиенты',
                'ordering': ['full_name'],
            },
        ),
        migrations.CreateModel(
            name='Employee',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('full_name', models.CharField(max_length=160, verbose_name='ФИО')),
                ('role', models.CharField(choices=[('barber', 'Барбер'), ('admin', 'Администратор'), ('manager', 'Управляющий')], default='barber', max_length=32, verbose_name='Роль')),
                ('phone', models.CharField(blank=True, max_length=32, verbose_name='Телефон')),
                ('commission_percent', models.PositiveIntegerField(default=35, verbose_name='Комиссия, %')),
                ('active', models.BooleanField(default=True, verbose_name='Активен')),
            ],
            options={
                'verbose_name': 'сотрудник',
                'verbose_name_plural': 'сотрудники',
                'ordering': ['full_name'],
            },
        ),
        migrations.CreateModel(
            name='Material',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120, verbose_name='Материал')),
                ('unit', models.CharField(default='шт', max_length=24, verbose_name='Ед. изм.')),
                ('stock', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Остаток')),
                ('minimum_stock', models.DecimalField(decimal_places=2, default=Decimal('1.00'), max_digits=10, verbose_name='Минимальный остаток')),
                ('unit_cost', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Стоимость единицы')),
            ],
            options={
                'verbose_name': 'материал',
                'verbose_name_plural': 'материалы',
                'ordering': ['title'],
            },
        ),
        migrations.CreateModel(
            name='Service',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120, verbose_name='Название')),
                ('duration_minutes', models.PositiveIntegerField(verbose_name='Длительность, мин')),
                ('price', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Цена')),
                ('active', models.BooleanField(default=True, verbose_name='Активна')),
            ],
            options={
                'verbose_name': 'услуга',
                'verbose_name_plural': 'услуги',
                'ordering': ['title'],
            },
        ),
        migrations.CreateModel(
            name='Appointment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start_at', models.DateTimeField(verbose_name='Дата и время')),
                ('status', models.CharField(choices=[('scheduled', 'Запланирована'), ('completed', 'Клиент пришел'), ('cancelled', 'Отказ'), ('no_show', 'Не пришел')], default='scheduled', max_length=32, verbose_name='Статус')),
                ('comment', models.CharField(blank=True, max_length=240, verbose_name='Комментарий')),
                ('client', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='appointments', to='crm.client', verbose_name='Клиент')),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='appointments', to='crm.employee', verbose_name='Сотрудник')),
                ('service', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='appointments', to='crm.service', verbose_name='Услуга')),
            ],
            options={
                'verbose_name': 'запись',
                'verbose_name_plural': 'записи',
                'ordering': ['-start_at'],
            },
        ),
        migrations.CreateModel(
            name='MaterialExpense',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Количество')),
                ('used_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Списано')),
                ('appointment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='material_expenses', to='crm.appointment', verbose_name='Запись')),
                ('material', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='expenses', to='crm.material', verbose_name='Материал')),
            ],
            options={
                'verbose_name': 'расход материала',
                'verbose_name_plural': 'расход материалов',
                'ordering': ['-used_at'],
            },
        ),
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Сумма')),
                ('method', models.CharField(choices=[('cash', 'Наличные'), ('card', 'Карта'), ('transfer', 'Перевод')], default='card', max_length=32, verbose_name='Способ оплаты')),
                ('paid_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Оплачено')),
                ('appointment', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='payment', to='crm.appointment', verbose_name='Запись')),
            ],
            options={
                'verbose_name': 'оплата',
                'verbose_name_plural': 'оплаты',
                'ordering': ['-paid_at'],
            },
        ),
        migrations.CreateModel(
            name='Receipt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.CharField(max_length=32, unique=True, verbose_name='Номер чека')),
                ('fiscal_mark', models.CharField(max_length=64, verbose_name='Фискальный признак')),
                ('issued_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Создан')),
                ('payment', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='receipt', to='crm.payment', verbose_name='Оплата')),
            ],
            options={
                'verbose_name': 'чек',
                'verbose_name_plural': 'чеки',
                'ordering': ['-issued_at'],
            },
        ),
    ]
