from django.contrib import admin
from .models import Category, Product, ProductBundleItem, ProductVersion


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'parent', 'order')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'format', 'price', 'discount_price', 'status', 'featured')
    list_filter = ('status', 'format', 'featured', 'category')
    search_fields = ('name', 'sku', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')


admin.site.register(ProductBundleItem)
admin.site.register(ProductVersion)
