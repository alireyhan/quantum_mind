from django.db import migrations


OLD_PACKAGE_NAMES = [
    '30 Minute Plan',
    '1 Hour Plan',
    '5 Hour Plan',
]

NEW_PACKAGES = [
    {'name': 'Silver', 'minutes': 30, 'price_cents': 999, 'sort_order': 1},
    {'name': 'Gold', 'minutes': 70, 'price_cents': 1999, 'sort_order': 2},
    {'name': 'Platinum', 'minutes': 130, 'price_cents': 3499, 'sort_order': 3},
]


def seed_new_packages(apps, schema_editor):
    CreditPackage = apps.get_model('credits', 'CreditPackage')

    # Deactivate old plans so they no longer appear in the API
    CreditPackage.objects.filter(name__in=OLD_PACKAGE_NAMES).update(is_active=False)

    # Create or update the new Silver / Gold / Platinum plans
    for package in NEW_PACKAGES:
        CreditPackage.objects.update_or_create(
            name=package['name'],
            defaults={
                'minutes': package['minutes'],
                'price_cents': package['price_cents'],
                'sort_order': package['sort_order'],
                'is_active': True,
            },
        )


def reverse_seed(apps, schema_editor):
    CreditPackage = apps.get_model('credits', 'CreditPackage')

    # Remove the new plans
    CreditPackage.objects.filter(
        name__in=[p['name'] for p in NEW_PACKAGES]
    ).delete()

    # Reactivate the old plans
    CreditPackage.objects.filter(name__in=OLD_PACKAGE_NAMES).update(is_active=True)


class Migration(migrations.Migration):
    dependencies = [
        ('credits', '0003_initial'),
    ]

    operations = [
        migrations.RunPython(seed_new_packages, reverse_seed),
    ]
