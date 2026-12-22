from django import forms
from .models import User

class WinWinUserCreationForm(forms.ModelForm):
    password1=forms.CharField(label="رمز عبور",widget=forms.PasswordInput)
    password2=forms.CharField(label="تکرار رمز عبور",widget=forms.PasswordInput)
    class Meta:
        model=User
        fields=("phone","role")
    def clean_password2(self):
        a=self.cleaned_data.get("password1");b=self.cleaned_data.get("password2")
        if a and b and a!=b:raise forms.ValidationError("رمزهای عبور یکسان نیستند.")
        return b
    def save(self,commit=True):
        user=super().save(commit=False);user.set_password(self.cleaned_data["password1"])
        if commit:user.save()
        return user
