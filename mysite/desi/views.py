import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect, render

from .models import FoodItem, Order, OrderItem, RestaurantPartner, UserProfile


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

STATIC_RESTAURANTS = [
    {
        "slug": "spice-route-kitchen",
        "name": "Spice Route Kitchen",
        "tagline": "Biryani, North Indian, Kebabs",
        "rating": "4.7",
        "delivery_time": "25-30 min",
        "price_for_two": 299,
        "offer": "Flat 25% off on dinner specials",
        "accent": "sunset",
        "description": "Comforting Indian classics with rich gravies, smoky grills, and fragrant biryanis.",
        "top_items": ["Royal biryani", "Tandoori platter", "Butter chicken"],
        "menu_items": [
            {"id": "srk-1", "name": "Royal Chicken Biryani", "price": 289, "category": "Biryani", "description": "Long-grain basmati layered with saffron rice and spiced chicken."},
            {"id": "srk-2", "name": "Paneer Lababdar", "price": 249, "category": "Main Course", "description": "Creamy tomato gravy finished with kasuri methi and butter."},
            {"id": "srk-3", "name": "Tandoori Platter", "price": 329, "category": "Starters", "description": "Charred kebabs with mint dip, onions, and lemon."},
            {"id": "srk-4", "name": "Garlic Naan", "price": 69, "category": "Breads", "description": "Fresh tandoor naan brushed with garlic butter."},
        ],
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
        "description": "Freshly made South Indian comfort food built for breakfast, lunch, and tiffin cravings.",
        "top_items": ["Masala dosa", "Idli trio", "Pongal bowl"],
        "menu_items": [
            {"id": "mm-1", "name": "Masala Dosa", "price": 129, "category": "Dosa", "description": "Golden crisp dosa with potato masala, chutney, and sambar."},
            {"id": "mm-2", "name": "Idli Trio", "price": 99, "category": "Breakfast", "description": "Three soft idlis served with coconut chutney and hot sambar."},
            {"id": "mm-3", "name": "Ghee Pongal", "price": 139, "category": "Breakfast", "description": "Comforting rice-lentil pongal finished with ghee and pepper."},
            {"id": "mm-4", "name": "Filter Coffee", "price": 59, "category": "Beverages", "description": "Strong South Indian filter coffee with frothy milk."},
        ],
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
        "description": "Fast, bold Indo-Chinese bowls, stir-fries, and noodle plates with plenty of heat.",
        "top_items": ["Chilli paneer", "Schezwan noodles", "Manchurian bowl"],
        "menu_items": [
            {"id": "wtw-1", "name": "Chilli Paneer", "price": 219, "category": "Starters", "description": "Crisp paneer tossed in a spicy garlic-soy glaze."},
            {"id": "wtw-2", "name": "Schezwan Noodles", "price": 189, "category": "Noodles", "description": "Wok-tossed noodles with vegetables and house schezwan sauce."},
            {"id": "wtw-3", "name": "Veg Fried Rice", "price": 169, "category": "Rice", "description": "Smoky fried rice with spring onion, cabbage, and peppers."},
            {"id": "wtw-4", "name": "Manchurian Bowl", "price": 229, "category": "Combo", "description": "Vegetable manchurian with fried rice and extra sauce."},
        ],
    },
]

STATIC_RESTAURANTS_BY_SLUG = {restaurant["slug"]: restaurant for restaurant in STATIC_RESTAURANTS}
ACCENTS = ["sunset", "leaf", "ember"]


def get_user_profile(user):
    if not user.is_authenticated:
        return None
    profile, _ = UserProfile.objects.get_or_create(user=user, defaults={"role": UserProfile.ROLE_CUSTOMER})
    return profile


def serialize_partner_restaurant(restaurant):
    menu_items = restaurant.menu_items.filter(availability=True).order_by("id")
    accent = ACCENTS[(restaurant.id or 1) % len(ACCENTS)]
    top_items = [item.food_name for item in menu_items[:3]]
    average_price = menu_items.first().price if menu_items.exists() else Decimal("199")
    return {
        "slug": restaurant.slug,
        "name": restaurant.restaurant_name,
        "tagline": ", ".join(restaurant.cuisines[:3]) or "Fresh restaurant menu",
        "rating": "4.5",
        "delivery_time": f"{max(15, restaurant.delivery_radius * 5)}-{max(25, restaurant.delivery_radius * 7)} min",
        "price_for_two": int(average_price) * 2,
        "offer": "Owner-managed menu now live",
        "accent": accent,
        "description": f"{restaurant.restaurant_name} in {restaurant.city} serving {', '.join(restaurant.cuisines) or 'fresh dishes'} for nearby delivery.",
        "top_items": top_items or ["Freshly added menu items coming in"],
        "menu_items": [
            {
                "id": str(item.id),
                "name": item.food_name,
                "price": item.price,
                "category": item.category,
                "description": item.description,
                "image_url": item.image_url,
            }
            for item in menu_items
        ],
        "is_dynamic": True,
        "restaurant_id": restaurant.id,
    }


def get_restaurant_payload(slug):
    if slug in STATIC_RESTAURANTS_BY_SLUG:
        payload = STATIC_RESTAURANTS_BY_SLUG[slug].copy()
        payload["is_dynamic"] = False
        return payload, None

    restaurant = RestaurantPartner.objects.filter(slug=slug).first()
    if not restaurant:
        raise Http404("Restaurant not found")
    return serialize_partner_restaurant(restaurant), restaurant


def home(request):
    owner_restaurants = [serialize_partner_restaurant(restaurant) for restaurant in RestaurantPartner.objects.order_by("-updated_at")]
    featured_restaurants = owner_restaurants + STATIC_RESTAURANTS
    context = {
        "featured_restaurants": featured_restaurants,
        "cuisine_highlights": [
            {"name": "Biryani", "caption": "Rich dum biryanis"},
            {"name": "South Indian", "caption": "Hot dosas and idlis"},
            {"name": "Indo-Chinese", "caption": "Noodles, rice, and wok bowls"},
            {"name": "Desserts", "caption": "Kulfi, brownies, and sweets"},
        ],
        "stats": {
            "restaurants": len(featured_restaurants),
            "delivery_time": "30 min average",
            "cities": f"{len(CITY_OPTIONS)} city zones",
        },
        "user_profile": get_user_profile(request.user) if request.user.is_authenticated else None,
    }
    return render(request, "index.html", context)


def login_view(request):
    profile = get_user_profile(request.user) if request.user.is_authenticated else None
    if request.user.is_authenticated and request.method == "GET":
        return redirect("dashboard" if profile and profile.role == UserProfile.ROLE_OWNER else "home")

    if request.method == "POST":
        form_type = request.POST.get("form_type")

        if form_type == "login":
            email = request.POST.get("email", "").strip().lower()
            password = request.POST.get("password", "")

            user = authenticate(request, username=email, password=password)
            if user:
                login(request, user)
                profile = get_user_profile(user)
                messages.success(request, "Welcome back. Your account is ready.")
                if request.GET.get("next"):
                    return redirect(request.GET["next"])
                return redirect("dashboard" if profile.role == UserProfile.ROLE_OWNER else "home")
            messages.error(request, "Invalid email or password.")

        elif form_type == "signup":
            name = request.POST.get("name", "").strip()
            email = request.POST.get("email", "").strip().lower()
            password = request.POST.get("password", "")
            role = request.POST.get("role", UserProfile.ROLE_CUSTOMER)

            if role not in {UserProfile.ROLE_CUSTOMER, UserProfile.ROLE_OWNER}:
                role = UserProfile.ROLE_CUSTOMER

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
                UserProfile.objects.create(user=user, role=role)
                login(request, user)
                messages.success(request, "Account created successfully.")
                return redirect("register_restaurant" if role == UserProfile.ROLE_OWNER else "home")

    return render(request, "login.html")


def signup_view(request):
    return redirect("/login/?tab=signup")


@login_required
def dashboard(request):
    user_profile = get_user_profile(request.user)

    if user_profile.role == UserProfile.ROLE_OWNER:
        partner_profile = RestaurantPartner.objects.filter(user=request.user).first()

        if request.method == "POST" and request.POST.get("form_type") == "menu_item":
            if not partner_profile:
                messages.error(request, "Create your restaurant profile before adding food items.")
                return redirect("register_restaurant")

            FoodItem.objects.create(
                restaurant=partner_profile,
                food_name=request.POST.get("food_name", "").strip(),
                price=Decimal(request.POST.get("price", "0")),
                description=request.POST.get("description", "").strip(),
                category=request.POST.get("category", "").strip(),
                image_url=request.POST.get("image_url", "").strip(),
                availability=True,
            )
            messages.success(request, "Menu item added successfully.")
            return redirect("dashboard")

        context = {
            "account_role": "owner",
            "partner_profile": partner_profile,
            "menu_items": partner_profile.menu_items.order_by("-id") if partner_profile else [],
            "recent_orders": partner_profile.orders.select_related("user").order_by("-order_date")[:6] if partner_profile else [],
        }
        return render(request, "dashboard.html", context)

    customer_orders = Order.objects.filter(user=request.user).select_related("restaurant").prefetch_related("items__food").order_by("-order_date")
    return render(
        request,
        "dashboard.html",
        {
            "account_role": "customer",
            "customer_orders": customer_orders,
        },
    )


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("home")


@login_required
def register_restaurant(request):
    user_profile = get_user_profile(request.user)
    if user_profile.role != UserProfile.ROLE_OWNER:
        messages.error(request, "Only restaurant owners can register a restaurant.")
        return redirect("dashboard")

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
        messages.success(request, f"{profile.restaurant_name} is ready in your owner dashboard.")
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
    restaurant_payload, restaurant_obj = get_restaurant_payload(slug)

    if request.method != "POST":
        return redirect("restaurant_menu", slug=slug)

    if not request.user.is_authenticated:
        messages.error(request, "Please login as a customer to place your order.")
        return redirect(f"/login/?next=/restaurants/{slug}/")

    user_profile = get_user_profile(request.user)
    if user_profile.role != UserProfile.ROLE_CUSTOMER:
        messages.error(request, "Restaurant owners can manage menus, but customers place orders.")
        return redirect("dashboard")

    raw_cart = request.POST.get("cart_payload", "[]")
    try:
        cart_items = json.loads(raw_cart)
    except json.JSONDecodeError:
        messages.error(request, "Your cart could not be processed. Please try again.")
        return redirect("restaurant_menu", slug=slug)

    valid_items = []

    if restaurant_obj:
        db_items = {
            str(item.id): item
            for item in restaurant_obj.menu_items.filter(availability=True)
        }
        for entry in cart_items:
            item_id = entry.get("id")
            quantity = int(entry.get("qty", 0))
            if item_id in db_items and quantity > 0:
                valid_items.append((db_items[item_id], quantity))
    else:
        catalog_by_id = {item["id"]: item for item in restaurant_payload["menu_items"]}
        for entry in cart_items:
            item_id = entry.get("id")
            quantity = int(entry.get("qty", 0))
            if item_id in catalog_by_id and quantity > 0:
                valid_items.append((catalog_by_id[item_id], quantity))

    if not valid_items:
        messages.error(request, "Add at least one item before checkout.")
        return redirect("restaurant_menu", slug=slug)

    total_price = sum(
        (item.price if restaurant_obj else Decimal(str(item["price"]))) * quantity
        for item, quantity in valid_items
    )
    order = Order.objects.create(
        user=request.user,
        restaurant=restaurant_obj,
        total_price=total_price,
        order_status="placed",
    )

    item_count = 0
    for item, quantity in valid_items:
        if restaurant_obj:
            food = item
            item_price = item.price
            item_name = item.food_name
        else:
            food, _ = FoodItem.objects.get_or_create(
                restaurant=None,
                food_name=item["name"],
                defaults={
                    "price": Decimal(str(item["price"])),
                    "description": item["description"],
                    "category": item["category"],
                    "availability": True,
                },
            )
            item_price = Decimal(str(item["price"]))
            item_name = item["name"]

        OrderItem.objects.create(order=order, food=food, quantity=quantity, price=item_price)
        item_count += quantity

    request.session["last_order_confirmation"] = {
        "id": order.id,
        "restaurant_name": restaurant_payload["name"],
        "item_count": item_count,
        "total": str(total_price),
    }
    messages.success(request, f"Order placed from {restaurant_payload['name']}.")
    return redirect("restaurant_menu", slug=slug)


def restaurant_menu(request, slug):
    restaurant, _ = get_restaurant_payload(slug)
    order_confirmation = request.session.pop("last_order_confirmation", None)
    return render(
        request,
        "homepage.html",
        {
            "restaurant": restaurant,
            "order_confirmation": order_confirmation,
            "user_profile": get_user_profile(request.user) if request.user.is_authenticated else None,
        },
    )
