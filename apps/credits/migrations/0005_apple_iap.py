from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('credits', '0004_seed_credit_packages'),
    ]

    operations = [
        migrations.AddField(
            model_name='creditpackage',
            name='apple_product_id',
            field=models.CharField(
                blank=True,
                help_text='Apple App Store product ID for iOS in-app purchases (e.g. com.app.credits.silver).',
                max_length=255,
            ),
        ),
        migrations.CreateModel(
            name='AppleIAPTransaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('transaction_id', models.CharField(db_index=True, max_length=255)),
                ('original_transaction_id', models.CharField(db_index=True, max_length=255)),
                ('product_id', models.CharField(max_length=255)),
                ('quantity', models.PositiveIntegerField(default=1)),
                ('environment', models.CharField(choices=[('Sandbox', 'Sandbox'), ('Production', 'Production')], max_length=20)),
                ('receipt_data', models.TextField(blank=True, help_text='Base64 App Store receipt (stored for debugging).')),
                ('package', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='apple_iap_transactions', to='credits.creditpackage')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='apple_iap_transactions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Apple IAP Transaction',
                'verbose_name_plural': 'Apple IAP Transactions',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='appleiaptransaction',
            constraint=models.UniqueConstraint(fields=('original_transaction_id',), name='unique_apple_original_transaction'),
        ),
    ]
