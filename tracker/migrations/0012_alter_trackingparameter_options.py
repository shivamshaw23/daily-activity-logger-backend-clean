from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('tracker', '0011_seed_tracking_preferences'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='trackingparameter',
            options={
                'ordering': ['section__name', 'name'],
                'verbose_name': 'Tracking preference',
                'verbose_name_plural': 'Tracking preferences',
            },
        ),
    ]
