from django.db import migrations


PACKAGE_APPLE_IDS = {
    'Silver': 'org.brightypno.minutes.silver30',
    'Gold': 'org.brightypno.minutes.gold70',
    'Platinum': 'org.brightypno.minutes.platinum130',
}


def update_apple_product_ids(apps, schema_editor):
    CreditPackage = apps.get_model('credits', 'CreditPackage')
    for name, apple_product_id in PACKAGE_APPLE_IDS.items():
        CreditPackage.objects.filter(name=name).update(apple_product_id=apple_product_id)


def reverse_update(apps, schema_editor):
    CreditPackage = apps.get_model('credits', 'CreditPackage')
    for name in PACKAGE_APPLE_IDS:
        CreditPackage.objects.filter(name=name).update(apple_product_id='')


class Migration(migrations.Migration):
    dependencies = [
        ('credits', '0005_apple_iap'),
    ]

    operations = [
        migrations.RunPython(update_apple_product_ids, reverse_update),
    ]
