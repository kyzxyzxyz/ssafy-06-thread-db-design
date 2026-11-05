from django import forms

from .models import Book, Comment, Thread


class BootstrapFormMixin:
    """모든 위젯에 Bootstrap 5 클래스를 자동으로 붙여주는 Mixin."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxSelectMultiple, forms.CheckboxInput)):
                css = 'form-check-input'
            elif isinstance(widget, forms.Select):
                css = 'form-select'
            else:
                css = 'form-control'
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {css}".strip()


class BookForm(BootstrapFormMixin, forms.ModelForm):
    """F606: 도서 입력 Form"""

    class Meta:
        model = Book
        fields = ('title', 'description', 'customer_review_rank', 'author', 'category')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 6}),
            'customer_review_rank': forms.NumberInput(attrs={'min': 0, 'max': 10, 'step': 0.1}),
        }


class ThreadForm(BootstrapFormMixin, forms.ModelForm):
    """F606: 쓰레드 입력 Form"""

    class Meta:
        model = Thread
        fields = ('title', 'content', 'reading_date')
        widgets = {
            'content': forms.Textarea(attrs={'rows': 8}),
            'reading_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class CommentForm(BootstrapFormMixin, forms.ModelForm):
    """F627: 댓글 입력 Form"""

    class Meta:
        model = Comment
        fields = ('content',)
        labels = {'content': ''}
        widgets = {
            'content': forms.TextInput(attrs={'placeholder': '댓글을 입력하세요'}),
        }
