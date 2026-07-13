from django.contrib import admin
from .models import CreditTransaction, CreditPackage, AppleIAPTransaction


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'transaction_type', 'minutes_amount', 'description', 'created_at']
    list_filter = ['transaction_type']
    search_fields = ['user__email', 'description']
    readonly_fields = ['user', 'transaction_type', 'minutes_amount', 'description', 'session', 'created_at']

    def has_add_permission(self, request):
        return False  # Transactions are system-generated only

    def has_delete_permission(self, request, obj=None):
        return False  # Immutable ledger


@admin.register(CreditPackage)
class CreditPackageAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'minutes', 'price_cents', 'price_dollars',
        'apple_product_id', 'is_active', 'sort_order',
    ]
    list_editable = ['is_active', 'sort_order']
    ordering = ['sort_order']
    search_fields = ['name', 'apple_product_id']


@admin.register(AppleIAPTransaction)
class AppleIAPTransactionAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'product_id', 'package', 'transaction_id',
        'original_transaction_id', 'environment', 'created_at',
    ]
    list_filter = ['environment']
    search_fields = ['user__email', 'product_id', 'transaction_id', 'original_transaction_id']
    readonly_fields = [
        'user', 'package', 'transaction_id', 'original_transaction_id',
        'product_id', 'quantity', 'environment', 'receipt_data', 'created_at', 'updated_at',
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
