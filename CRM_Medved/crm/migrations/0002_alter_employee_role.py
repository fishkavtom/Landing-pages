from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('crm', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='employee',
            name='role',
            field=models.CharField(choices=[('barber', 'Барбер'), ('admin', 'Администратор')], default='barber', max_length=32, verbose_name='Роль'),
        ),
    ]
