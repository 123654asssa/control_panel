from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.product_list, name='catalog_products'),
    path('products/create/', views.product_create, name='catalog_product_create'),
    path('aliases/create/', views.alias_create, name='catalog_alias_create'),
    path('units/', views.unit_list, name='catalog_units'),
    path('units/create/', views.unit_create, name='catalog_unit_create'),
    path('conversions/create/', views.conversion_create, name='catalog_conversion_create'),
]
