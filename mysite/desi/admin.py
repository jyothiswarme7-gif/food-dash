from django.contrib import admin

from .models import FoodItem, Order, OrderItem, RestaurantPartner, UserProfile


@admin.register(RestaurantPartner)
class RestaurantPartnerAdmin(admin.ModelAdmin):
    list_display = ("restaurant_name", "owner_name", "city", "status", "updated_at")
    list_filter = ("status", "city")
    search_fields = ("restaurant_name", "owner_name", "email", "fssai")


admin.site.register(FoodItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(UserProfile)
