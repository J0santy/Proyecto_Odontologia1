from django import forms
from .models import Pedido

class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Pedido
        # Estos son los campos que el usuario llenará en el checkout
        fields = ['tipo_entrega', 'direccion_entrega', 'metodo_pago']
        
        # Añadimos clases de Bootstrap para que se vea bien
        widgets = {
            'tipo_entrega': forms.Select(attrs={'class': 'form-select'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-select'}),
            'direccion_entrega': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3, 
                'placeholder': 'Escribe tu dirección si seleccionaste domicilio...'
            }),
        }
        
        # Etiquetas para que se vean bonitas en el formulario
        labels = {
            'tipo_entrega': '¿Cómo deseas recibir tu pedido?',
            'metodo_pago': 'Método de pago',
            'direccion_entrega': 'Dirección de envío (Solo si es a domicilio)',
        }