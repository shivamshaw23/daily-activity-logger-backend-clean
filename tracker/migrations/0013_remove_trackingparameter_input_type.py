from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('tracker', '0012_alter_trackingparameter_options'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='trackingparameter',
            name='input_type',
        ),
    ]
