from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("logout/", views.logout_view, name="logout"),
    path("register-restaurant/", views.register_restaurant, name="register_restaurant"),
    path("restaurants/<slug:slug>/checkout/", views.checkout_order, name="checkout_order"),
    path("restaurants/<slug:slug>/", views.restaurant_menu, name="restaurant_menu"),
]
