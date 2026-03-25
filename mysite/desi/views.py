import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect, render

from .models import FoodItem, Order, OrderItem, RestaurantPartner


FEATURED_RESTAURANTS = [
    {
        "slug": "spice-route-kitchen",
        "name": "Spice Route Kitchen",
        "tagline": "Biryani, North Indian, Kebabs",
        "rating": "4.7",
        "delivery_time": "25-30 min",
        "price_for_two": 299,
        "offer": "Flat 25% off on dinner specials",
        "accent": "sunset",
        "top_items": ["Royal biryani", "Tandoori platter", "Butter chicken"],
    },
    {
        "slug": "madras-morning",
        "name": "Madras Morning",
        "tagline": "South Indian breakfast and filter coffee",
        "rating": "4.6",
        "delivery_time": "20-25 min",
        "price_for_two": 199,
        "offer": "Free mini coffee on combos",
        "accent": "leaf",
        "top_items": ["Masala dosa", "Idli trio", "Pongal bowl"],
    },
    {
        "slug": "wok-this-way",
        "name": "Wok This Way",
        "tagline": "Indo-Chinese favourites and noodles",
        "rating": "4.4",
        "delivery_time": "30-35 min",
        "price_for_two": 259,
        "offer": "Buy 1 get 1 on fried rice",
        "accent": "ember",
        "top_items": ["Chilli paneer", "Schezwan noodles", "Manchurian bowl"],
    },
]

CITY_OPTIONS = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Pune"]
CUISINE_OPTIONS = [
    "North Indian",
    "South Indian",
    "Chinese",
    "Street Food",
    "Biryani",
    "Pizza",
    "Desserts",
]


MENU_CATALOG = {
    "spice-route-kitchen": {
        "name": "Spice Route Kitchen",
        "rating": "4.7",
        "delivery_time": "25-30 min",
        "description": "Comforting Indian classics with rich gravies, smoky grills, and fragrant biryanis.",
        "accent": "sunset",
        "menu_items": [
            {"id": "srk-1", "name": "Royal Chicken Biryani", "price": 289, "category": "Biryani", "description": "Long-grain basmati layered with saffron rice and spiced chicken."},
            {"id": "srk-2", "name": "Paneer Lababdar", "price": 249, "category": "Main Course", "description": "Creamy tomato gravy finished with kasuri methi and butter."},
            {"id": "srk-3", "name": "Tandoori Platter", "price": 329, "category": "Starters", "description": "Charred kebabs with mint dip, onions, and lemon."},
            {"id": "srk-4", "name": "Garlic Naan", "price": 69, "category": "Breads", "description": "Fresh tandoor naan brushed with garlic butter."},
        ],
    },
    "madras-morning": {
        "name": "Madras Morning",
        "rating": "4.6",
        "delivery_time": "20-25 min",
        "description": "Freshly made South Indian comfort food built for breakfast, lunch, and tiffin cravings.",
        "accent": "leaf",
        "menu_items": [
            {"id": "mm-1", "name": "Masala Dosa", "price": 129, "category": "Dosa", "description": "Golden crisp dosa with potato masala, chutney, and sambar."},
            {"id": "mm-2", "name": "Idli Trio", "price": 99, "category": "Breakfast", "description": "Three soft idlis served with coconut chutney and hot sambar."},
            {"id": "mm-3", "name": "Ghee Pongal", "price": 139, "category": "Breakfast", "description": "Comforting rice-lentil pongal finished with ghee and pepper."},
            {"id": "mm-4", "name": "Filter Coffee", "price": 59, "category": "Beverages", "description": "Strong South Indian filter coffee with frothy milk."},
        ],
    },
    "wok-this-way": {
        "name": "Wok This Way",
        "rating": "4.4",
        "delivery_time": "30-35 min",
        "description": "Fast, bold Indo-Chinese bowls, stir-fries, and noodle plates with plenty of heat.",
        "accent": "ember",
        "menu_items": [
            {"id": "wtw-1", "name": "Chilli Paneer", "price": 219, "category": "Starters", "description": "Crisp paneer tossed in a spicy garlic-soy glaze."},
            {"id": "wtw-2", "name": "Schezwan Noodles", "price": 189, "category": "Noodles", "description": "Wok-tossed noodles with vegetables and house schezwan sauce."},
            {"id": "wtw-3", "name": "Veg Fried Rice", "price": 169, "category": "Rice", "description": "Smoky fried rice with spring onion, cabbage, and peppers."},
            {"id": "wtw-4", "name": "Manchurian Bowl", "price": 229, "category": "Combo", "description": "Vegetable manchurian with fried rice and extra sauce."},
        ],
    },
}


def home(request):
    context = {
        "featured_restaurants": FEATURED_RESTAURANTS,
        "cuisine_highlights": [
            {"name": "Biryani", "caption": "Rich dum biryanis"},
            {"name": "South Indian", "caption": "Hot dosas and idlis"},
            {"name": "Indo-Chinese", "caption": "Noodles, rice, and wok bowls"},
            {"name": "Desserts", "caption": "Kulfi, brownies, and sweets"},
        ],
        "stats": {
            "restaurants": len(FEATURED_RESTAURANTS),
            "delivery_time": "30 min average",
            "cities": "5 city zones",
        },
    }
    return render(request, "index.html", context)


def login_view(request):
    if request.user.is_authenticated and request.method == "GET":
        return redirect("home")

    if request.method == "POST":
        form_type = request.POST.get("form_type")

        if form_type == "login":
            email = request.POST.get("email", "").strip().lower()
            password = request.POST.get("password", "")

            user = authenticate(request, username=email, password=password)
            if user:
                login(request, user)
                messages.success(request, "Welcome back. Your account is ready.")
                return redirect(request.GET.get("next") or "home")
            messages.error(request, "Invalid email or password.")

        elif form_type == "signup":
            name = request.POST.get("name", "").strip()
            email = request.POST.get("email", "").strip().lower()
            password = request.POST.get("password", "")

            if not name or not email or not password:
                messages.error(request, "Please fill in all required fields.")
            elif len(password) < 6:
                messages.error(request, "Password must be at least 6 characters.")
            elif User.objects.filter(username=email).exists():
                messages.error(request, "An account with this email already exists.")
            else:
                first_name, _, last_name = name.partition(" ")
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                login(request, user)
                messages.success(request, "Account created successfully.")
                return redirect("home")

    return render(request, "login.html")


def signup_view(request):
    return redirect("/login/?tab=signup")


@login_required
def dashboard(request):
    partner_profile = RestaurantPartner.objects.filter(user=request.user).first()
    return render(
        request,
        "dashboard.html",
        {"partner_profile": partner_profile},
    )


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("home")


@login_required
def register_restaurant(request):
    if request.method == "POST":
        cuisines = request.POST.getlist("cuisines")
        profile, _ = RestaurantPartner.objects.update_or_create(
            user=request.user,
            defaults={
                "restaurant_name": request.POST.get("restaurant_name", "").strip(),
                "owner_name": request.POST.get("owner_name", "").strip(),
                "email": request.POST.get("email", "").strip().lower(),
                "address": request.POST.get("address", "").strip(),
                "city": request.POST.get("city", "").strip(),
                "fssai": request.POST.get("fssai", "").strip(),
                "gstin": request.POST.get("gstin", "").strip(),
                "cuisines": cuisines,
                "open_time": request.POST.get("open_time") or None,
                "close_time": request.POST.get("close_time") or None,
                "delivery_radius": request.POST.get("radius") or 5,
            },
        )
        messages.success(
            request,
            f"{profile.restaurant_name} has been submitted for review.",
        )
        return redirect("dashboard")

    initial_data = RestaurantPartner.objects.filter(user=request.user).first()
    return render(
        request,
        "resataurentregister.html",
        {
            "partner_profile": initial_data,
            "city_options": CITY_OPTIONS,
            "cuisine_options": CUISINE_OPTIONS,
        },
    )


def checkout_order(request, slug):
    restaurant = MENU_CATALOG.get(slug)
    if not restaurant:
        raise Http404("Restaurant not found")

    if request.method != "POST":
        return redirect("restaurant_menu", slug=slug)

    if not request.user.is_authenticated:
        messages.error(request, "Please login to place your order.")
        return redirect(f"/login/?next=/restaurants/{slug}/")

    raw_cart = request.POST.get("cart_payload", "[]")
    try:
        cart_items = json.loads(raw_cart)
    except json.JSONDecodeError:
        messages.error(request, "Your cart could not be processed. Please try again.")
        return redirect("restaurant_menu", slug=slug)

    catalog_by_id = {item["id"]: item for item in restaurant["menu_items"]}
    valid_items = []

    for entry in cart_items:
        item_id = entry.get("id")
        quantity = int(entry.get("qty", 0))
        if item_id in catalog_by_id and quantity > 0:
            valid_items.append((catalog_by_id[item_id], quantity))

    if not valid_items:
        messages.error(request, "Add at least one item before checkout.")
        return redirect("restaurant_menu", slug=slug)

    total_price = sum(Decimal(str(item["price"])) * quantity for item, quantity in valid_items)
    order = Order.objects.create(
        user=request.user,
        total_price=total_price,
        order_status="placed",
    )

    for item, quantity in valid_items:
        food, _ = FoodItem.objects.get_or_create(
            food_name=item["name"],
            defaults={
                "price": Decimal(str(item["price"])),
                "description": item["description"],
                "category": item["category"],
                "availability": True,
            },
        )
        OrderItem.objects.create(
            order=order,
            food=food,
            quantity=quantity,
            price=Decimal(str(item["price"])),
        )

    request.session["last_order_confirmation"] = {
        "id": order.id,
        "restaurant_name": restaurant["name"],
        "item_count": sum(quantity for _, quantity in valid_items),
        "total": str(total_price),
    }
    return redirect("restaurant_menu", slug=slug)


def restaurant_menu(request, slug):
    restaurant = MENU_CATALOG.get(slug)
    if not restaurant:
        raise Http404("Restaurant not found")
    restaurant = {**restaurant, "slug": slug}
    order_confirmation = request.session.pop("last_order_confirmation", None)
    return render(
        request,
        "homepage.html",
        {
            "restaurant": restaurant,
            "order_confirmation": order_confirmation,
        },
    )
