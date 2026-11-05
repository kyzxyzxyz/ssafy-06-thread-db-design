from django.db import migrations

CATEGORIES = [
    '소설/시/희곡',
    '경제/경영',
    '자기계발',
    '인문/교양',
    '취미/실용',
    '어린이/청소년',
    '과학',
]


def create_categories(apps, schema_editor):
    Category = apps.get_model('books', 'Category')
    for name in CATEGORIES:
        Category.objects.get_or_create(name=name)


def delete_categories(apps, schema_editor):
    Category = apps.get_model('books', 'Category')
    Category.objects.filter(name__in=CATEGORIES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('books', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_categories, delete_categories),
    ]
