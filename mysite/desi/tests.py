from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import FoodItem, Order, OrderItem, RestaurantPartner, UserProfile


class FoodDeliveryFlowTests(TestCase):
    def test_home_page_renders(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "FoodDash")

    def test_customer_signup_creates_customer_profile(self):
        response = self.client.post(
            reverse("login"),
            {
                "form_type": "signup",
                "name": "Nehar Singh",
                "email": "nehar@example.com",
                "password": "secret123",
                "role": "customer",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username="nehar@example.com").exists())
        self.assertEqual(UserProfile.objects.get(user__username="nehar@example.com").role, "customer")

    def test_owner_signup_redirects_to_restaurant_setup(self):
        response = self.client.post(
            reverse("login"),
            {
                "form_type": "signup",
                "name": "Owner Singh",
                "email": "owner-signup@example.com",
                "password": "secret123",
                "role": "owner",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Partner registration")
        self.assertEqual(UserProfile.objects.get(user__username="owner-signup@example.com").role, "owner")

    def test_partner_registration_creates_profile(self):
        user = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="secret123",
        )
        UserProfile.objects.create(user=user, role="owner")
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

    def test_owner_can_add_menu_item(self):
        user = User.objects.create_user(
            username="chef@example.com",
            email="chef@example.com",
            password="secret123",
        )
        UserProfile.objects.create(user=user, role="owner")
        restaurant = RestaurantPartner.objects.create(
            user=user,
            restaurant_name="Chef Table",
            owner_name="Chef Owner",
            email="chef@example.com",
            address="10 Street",
            city="Mumbai",
            fssai="FSSAI001",
            cuisines=["North Indian"],
        )
        self.client.login(username="chef@example.com", password="secret123")

        response = self.client.post(
            reverse("dashboard"),
            {
                "form_type": "menu_item",
                "food_name": "Paneer Tikka",
                "category": "Starter",
                "price": "199",
                "description": "Smoky paneer starter",
                "image_url": "",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(FoodItem.objects.filter(restaurant=restaurant, food_name="Paneer Tikka").exists())

    def test_customer_can_order_owner_restaurant(self):
        owner = User.objects.create_user(username="owner2@example.com", email="owner2@example.com", password="secret123")
        UserProfile.objects.create(user=owner, role="owner")
        restaurant = RestaurantPartner.objects.create(
            user=owner,
            restaurant_name="Owner Kitchen",
            owner_name="Owner Two",
            email="owner2@example.com",
            address="22 Road",
            city="Delhi",
            fssai="FSSAI002",
            cuisines=["Biryani"],
        )
        food = FoodItem.objects.create(
            restaurant=restaurant,
            food_name="Chicken Biryani",
            price="250",
            description="Spicy biryani",
            category="Main",
        )

        customer = User.objects.create_user(username="buyer@example.com", email="buyer@example.com", password="secret123")
        UserProfile.objects.create(user=customer, role="customer")
        self.client.login(username="buyer@example.com", password="secret123")

        response = self.client.post(
            reverse("checkout_order", args=[restaurant.slug]),
            {"cart_payload": f'[{{"id": "{food.id}", "qty": 2}}]'},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.filter(user=customer, restaurant=restaurant).count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)
        self.assertContains(response, "Order placed successfully")
