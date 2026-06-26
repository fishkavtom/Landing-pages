from django import forms

from .models import Appointment, Client, Employee, Material, MaterialExpense, Payment, Service


class DarkFormMixin:
    def apply_control_classes(self):
        for field in self.fields.values():
            css_class = 'control'
            if isinstance(field.widget, forms.CheckboxInput):
                css_class = 'checkbox-control'
            if isinstance(field.widget, forms.RadioSelect):
                css_class = 'segmented-control'
            field.widget.attrs['class'] = css_class


class ClientForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = ['full_name', 'phone', 'email', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_control_classes()

    def clean(self):
        cleaned_data = super().clean()
        full_name = normalize_name(cleaned_data.get('full_name', ''))
        phone = normalize_phone(cleaned_data.get('phone', ''))
        if full_name and phone:
            duplicate = Client.objects.filter(full_name__iexact=full_name, phone=phone)
            if self.instance.pk:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise forms.ValidationError('Клиент с таким ФИО и номером телефона уже есть в базе.')
            phone_owner = Client.objects.filter(phone=phone)
            if self.instance.pk:
                phone_owner = phone_owner.exclude(pk=self.instance.pk)
            if phone_owner.exists():
                raise forms.ValidationError('Этот телефон уже закреплен за другим клиентом.')
            cleaned_data['full_name'] = full_name
            cleaned_data['phone'] = phone
        return cleaned_data


class EmployeeForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['full_name', 'role', 'phone', 'commission_percent', 'active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_control_classes()


class ServiceForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = Service
        fields = ['title', 'duration_minutes', 'price', 'active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_control_classes()


class AppointmentForm(DarkFormMixin, forms.ModelForm):
    CLIENT_MODE_CHOICES = [
        ('existing', 'Выбрать клиента из базы'),
        ('new', 'Новый клиент'),
    ]

    client_mode = forms.ChoiceField(
        label='Клиент',
        choices=CLIENT_MODE_CHOICES,
        widget=forms.RadioSelect,
        initial='existing',
    )
    existing_client_phone = forms.CharField(label='Телефон клиента из базы', max_length=32, required=False)
    new_client_full_name = forms.CharField(label='ФИО нового клиента', max_length=160, required=False)
    new_client_phone = forms.CharField(label='Телефон нового клиента', max_length=32, required=False)

    class Meta:
        model = Appointment
        fields = ['client', 'employee', 'service', 'start_at', 'status', 'comment']
        widgets = {
            'start_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'comment': forms.TextInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].widget = forms.HiddenInput()
        self.fields['client'].required = False
        if self.instance.pk:
            self.fields['client_mode'].initial = 'existing'
            self.fields['existing_client_phone'].initial = self.instance.client.phone
        self.fields['employee'].label = 'Барбер'
        self.fields['employee'].queryset = Employee.objects.filter(active=True, role=Employee.Role.BARBER)
        self.fields['service'].queryset = Service.objects.filter(active=True)
        self.fields['start_at'].input_formats = ['%Y-%m-%dT%H:%M']
        self.order_fields([
            'client_mode',
            'client',
            'existing_client_phone',
            'new_client_full_name',
            'new_client_phone',
            'employee',
            'service',
            'start_at',
            'status',
            'comment',
        ])
        self.apply_control_classes()

    def clean(self):
        cleaned_data = super().clean()
        client_mode = cleaned_data.get('client_mode')
        existing_client_phone = normalize_phone(cleaned_data.get('existing_client_phone', ''))
        new_client_full_name = normalize_name(cleaned_data.get('new_client_full_name', ''))
        new_client_phone = normalize_phone(cleaned_data.get('new_client_phone', ''))

        if client_mode == 'existing':
            if not existing_client_phone:
                raise forms.ValidationError('Введите номер телефона клиента из базы.')
            client = Client.objects.filter(phone=existing_client_phone).first()
            if not client:
                raise forms.ValidationError('Клиент с таким номером телефона не найден в базе.')
            cleaned_data['client'] = client
            cleaned_data['existing_client_phone'] = existing_client_phone
            cleaned_data['new_client_full_name'] = ''
            cleaned_data['new_client_phone'] = ''
            return cleaned_data

        if not (new_client_full_name and new_client_phone):
            raise forms.ValidationError('Для нового клиента нужно заполнить ФИО и телефон.')

        if new_client_full_name and new_client_phone:
            phone_owner = Client.objects.filter(phone=new_client_phone).first()
            if phone_owner and phone_owner.full_name.casefold() != new_client_full_name.casefold():
                raise forms.ValidationError('Этот телефон уже закреплен за другим ФИО.')
            cleaned_data['new_client_full_name'] = new_client_full_name
            cleaned_data['new_client_phone'] = new_client_phone
        return cleaned_data

    def save(self, commit=True):
        appointment = super().save(commit=False)
        new_client_full_name = self.cleaned_data.get('new_client_full_name')
        new_client_phone = self.cleaned_data.get('new_client_phone')
        if new_client_full_name and new_client_phone:
            client, _ = Client.objects.get_or_create(
                phone=new_client_phone,
                defaults={'full_name': new_client_full_name},
            )
            appointment.client = client
        if commit:
            appointment.save()
            self.save_m2m()
        return appointment


class PaymentForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['appointment', 'amount', 'method', 'paid_at']
        widgets = {
            'paid_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
        }

    def __init__(self, *args, appointment_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        appointment_queryset = Appointment.objects.select_related('client', 'service').filter(
            status=Appointment.Status.COMPLETED,
        )
        if self.instance.pk:
            appointment_queryset = appointment_queryset.exclude(payment__isnull=False) | Appointment.objects.filter(
                pk=self.instance.appointment_id,
            )
            self.fields['appointment'].disabled = True
        else:
            appointment_queryset = appointment_queryset.filter(payment__isnull=True)
            if appointment_id:
                appointment = Appointment.objects.get(pk=appointment_id)
                self.fields['appointment'].initial = appointment
                self.fields['appointment'].widget = forms.HiddenInput()
                self.fields['amount'].initial = appointment.service.price
        self.fields['appointment'].queryset = appointment_queryset.order_by('-start_at')
        self.fields['paid_at'].input_formats = ['%Y-%m-%dT%H:%M']
        self.apply_control_classes()


class MaterialForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = Material
        fields = ['title', 'unit', 'stock', 'minimum_stock', 'unit_cost']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_control_classes()


class MaterialExpenseForm(DarkFormMixin, forms.ModelForm):
    class Meta:
        model = MaterialExpense
        fields = ['appointment', 'material', 'quantity', 'used_at']
        widgets = {
            'used_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['appointment'].queryset = Appointment.objects.select_related('client', 'service').filter(
            status=Appointment.Status.COMPLETED,
        )
        self.fields['used_at'].input_formats = ['%Y-%m-%dT%H:%M']
        self.apply_control_classes()


def normalize_name(value):
    return ' '.join(str(value or '').split())


def normalize_phone(value):
    return ' '.join(str(value or '').split())
