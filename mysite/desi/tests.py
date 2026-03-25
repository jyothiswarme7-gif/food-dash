from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Order, OrderItem, RestaurantPartner


class FoodDeliveryFlowTests(TestCase):
    def test_home_page_renders(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "FoodDash")

    def test_signup_creates_user(self):
        response = self.client.post(
            reverse("login"),
            {
                "form_type": "signup",
                "name": "Nehar Singh",
                "email": "nehar@example.com",
                "password": "secret123",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username="nehar@example.com").exists())

    def test_partner_registration_creates_profile(self):
        user = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="secret123",
        )
        self.client.login(username="owner@example.com", password="secret123")

        response = self.client.post(
            reverse("register_restaurant"),
            {
                "restaurant_name": "The Curry House",
                "owner_name": "Owner Test",
                "email": "owner@example.com",
                "address": "12 Market Street",
                "city": "Bangalore",
                "fssai": "FSSAI123456",
                "gstin": "GST123",
                "cuisines": ["North Indian", "Biryani"],
                "open_time": "09:00",
                "close_time": "22:00",
                "radius": "8",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(RestaurantPartner.objects.filter(user=user).exists())
        self.assertContains(response, "The Curry House")

    def test_restaurant_menu_route_works(self):
        response = self.client.get(reverse("restaurant_menu", args=["spice-route-kitchen"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Royal Chicken Biryani")

    def test_checkout_creates_order_and_order_items(self):
        user = User.objects.create_user(
            username="buyer@example.com",
            email="buyer@example.com",
            password="secret123",
        )
        self.client.login(username="buyer@example.com", password="secret123")

        response = self.client.post(
            reverse("checkout_order", args=["spice-route-kitchen"]),
            {
                "cart_payload": '[{"id": "srk-1", "qty": 2}, {"id": "srk-4", "qty": 1}]',
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.filter(user=user).count(), 1)
        self.assertEqual(OrderItem.objects.count(), 2)
        self.assertContains(response, "Order placed successfully")
