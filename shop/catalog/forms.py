from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "text"]
        widgets = {
            "rating": forms.Select(
                choices=[(value, f"{value} из 5") for value in range(1, 6)]
            ),
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Расскажите о вашем опыте использования товара",
                }
            ),
        }

    def clean_rating(self):
        rating = self.cleaned_data.get("rating")

        if not 1 <= rating <= 5:
            raise forms.ValidationError("Оценка должна быть от 1 до 5.")

        return rating

    def clean_text(self):
        text = self.cleaned_data.get("text", "").strip()

        if len(text) < 10:
            raise forms.ValidationError("Отзыв должен содержать минимум 10 символов.")

        return text