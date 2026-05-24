from django.contrib import admin
from .models import Order, OrderItem, CartItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['price_at_purchase', 'commission_amount', 'artist_earnings']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ['order_number', 'buyer', 'status', 'total_with_tax', 'payment_method', 'created_at']
    list_filter   = ['status', 'payment_method']
    search_fields = ['order_number', 'buyer__username']
    inlines       = [OrderItemInline]
    readonly_fields = ['order_number', 'subtotal', 'total_commission', 'total_with_tax']

admin.site.register(CartItem)
