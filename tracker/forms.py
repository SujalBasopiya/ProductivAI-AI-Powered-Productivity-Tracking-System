from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import DailyEntry, SECURITY_QUESTIONS


class SignupForm(UserCreationForm):
    first_name        = forms.CharField(max_length=30)
    last_name         = forms.CharField(max_length=30)
    email             = forms.EmailField()
    password1         = forms.CharField(widget=forms.PasswordInput)
    password2         = forms.CharField(widget=forms.PasswordInput)
    security_question = forms.ChoiceField(choices=[('', '— Select a question —')] + list(SECURITY_QUESTIONS))
    security_answer   = forms.CharField(max_length=100, help_text='Your answer is case-insensitive.')

    class Meta:
        model  = User
        fields = ('first_name', 'last_name', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_security_question(self):
        q = self.cleaned_data.get('security_question')
        if not q:
            raise forms.ValidationError("Please select a security question.")
        return q

    def clean_security_answer(self):
        a = self.cleaned_data.get('security_answer', '').strip()
        if not a:
            raise forms.ValidationError("Please provide an answer to the security question.")
        return a

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email    = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email')


class DailyEntryForm(forms.ModelForm):
    class Meta:
        model  = DailyEntry
        exclude = ('user', 'prod_score', 'created_at')
        widgets = {
            'date':       forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time':   forms.TimeInput(attrs={'type': 'time'}),
            'notes':      forms.Textarea(attrs={'rows': 4}),
        }


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30)
    last_name  = forms.CharField(max_length=30)

    class Meta:
        model  = User
        fields = ('first_name', 'last_name', 'email')


# ── Forgot Password Forms ─────────────────────────────────────────────────────

class ForgotPasswordEmailForm(forms.Form):
    email = forms.EmailField(label='Email Address')

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if not User.objects.filter(username=email).exists():
            raise forms.ValidationError("No account found with this email address.")
        return email


class VerifyAnswerForm(forms.Form):
    answer = forms.CharField(
        max_length=100,
        label='Your Answer',
        widget=forms.TextInput(attrs={'placeholder': 'Type your answer…'}),
    )


class ResetPasswordForm(forms.Form):
    new_password1 = forms.CharField(
        label='New Password',
        min_length=8,
        widget=forms.PasswordInput(attrs={'placeholder': 'New password'}),
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Repeat new password'}),
    )

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('new_password1', '')
        p2 = cleaned.get('new_password2', '')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned

