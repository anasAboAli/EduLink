from django import forms
from .models import Course, Lesson

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ("category", "title", "description", "level", "price", "is_published")
        widgets = {"description": forms.Textarea(attrs={"rows": 5}), "price": forms.NumberInput(attrs={"min": "0", "step": "0.01"})}

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return price

class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ("title", "content", "order", "video_url")
        widgets = {"content": forms.Textarea(attrs={"rows": 8}), "order": forms.NumberInput(attrs={"min": "1"})}

class CourseSearchForm(forms.Form):
    q = forms.CharField(required=False, label="Search", max_length=100)
    category = forms.CharField(required=False)
    level = forms.ChoiceField(required=False, choices=[("", "All levels"), *Course.Level.choices])
