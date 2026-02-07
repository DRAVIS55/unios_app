from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from .models import Food, FoodImage, FoodOption, Offer
import json
from datetime import datetime

# Main admin view with JSON support
def food_admin(request):
    foods = Food.objects.all().prefetch_related("images", "options").order_by('-created_at')
    offers = Offer.objects.all().order_by('-start_date')
    
    # Check if client wants JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        food_list = []
        for food in foods:
            food_list.append({
                'id': food.id,
                'name': food.name,
                'description': food.description,
                'price': str(food.price),
                'images': [request.build_absolute_uri(img.image.url) for img in food.images.all()],
                'options': [opt.option for opt in food.options.all()],
                'created_at': food.created_at.isoformat(),
            })
        
        offer_list = []
        for offer in offers:
            offer_list.append({
                'id': offer.id,
                'title': offer.title,
                'description': offer.description,
                'discount': str(offer.discount) if offer.discount else None,
                'image': request.build_absolute_uri(offer.image.url) if offer.image else None,
                'start_date': offer.start_date.isoformat() if offer.start_date else None,
                'end_date': offer.end_date.isoformat() if offer.end_date else None,
                'is_active': offer.is_active,
                'created_at': offer.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'foods': food_list,
            'offers': offer_list,
            'total_foods': len(food_list),
            'total_offers': len(offer_list)
        })
    
    # Default HTML response
    return render(request, "mess/admin.html", {"foods": foods, "offers": offers})

# Add food item
@csrf_exempt
def add_food(request):
    if request.method == "POST":
        try:
            name = request.POST.get("name")
            description = request.POST.get("description", "")
            price = request.POST.get("price", 0)
            
            # Validate required fields
            if not name or not price:
                return JsonResponse({"success": False, "message": "Name and price are required"}, status=400)
            
            # Create food item
            food = Food.objects.create(name=name, description=description, price=price)

            # Save images
            for f in request.FILES.getlist("images"):
                FoodImage.objects.create(food=food, image=f)

            # Save options
            for opt in request.POST.getlist("options"):
                if opt.strip():
                    FoodOption.objects.create(food=food, option=opt.strip())

            return JsonResponse({
                "success": True, 
                "id": food.id, 
                "name": food.name, 
                "price": str(food.price),
                "message": "Food item added successfully"
            })
            
        except Exception as e:
            return JsonResponse({"success": False, "message": str(e)}, status=500)

    return JsonResponse({"success": False, "message": "Invalid request method"}, status=400)

# Edit food item
@csrf_exempt
def edit_food(request, food_id):
    if request.method == "POST":
        try:
            food = get_object_or_404(Food, id=food_id)
            
            name = request.POST.get("name")
            description = request.POST.get("description", "")
            price = request.POST.get("price", 0)
            
            # Update fields
            food.name = name
            food.description = description
            food.price = price
            food.save()
            
            # Clear existing options
            FoodOption.objects.filter(food=food).delete()
            
            # Save new options
            for opt in request.POST.getlist("options"):
                if opt.strip():
                    FoodOption.objects.create(food=food, option=opt.strip())
            
            # Save new images (if any)
            for f in request.FILES.getlist("images"):
                FoodImage.objects.create(food=food, image=f)

            return JsonResponse({
                "success": True, 
                "id": food.id, 
                "name": food.name, 
                "price": str(food.price),
                "message": "Food item updated successfully"
            })
            
        except Exception as e:
            return JsonResponse({"success": False, "message": str(e)}, status=500)
    
    return JsonResponse({"success": False, "message": "Invalid request method"}, status=400)

# Delete food item
@csrf_exempt
def delete_food(request, pk):
    if request.method == "POST":
        try:
            food = get_object_or_404(Food, id=pk)
            food.delete()
            return JsonResponse({"success": True, "message": "Food item deleted successfully"})
        except Exception as e:
            return JsonResponse({"success": False, "message": str(e)}, status=500)
    
    return JsonResponse({"success": False, "message": "Invalid request method"}, status=400)

# API endpoint for JSON food list
def api_foods_list(request):
    foods = Food.objects.all().prefetch_related("images", "options").order_by('-created_at')
    food_list = []
    
    for food in foods:
        food_data = {
            'id': food.id,
            'name': food.name,
            'description': food.description,
            'price': str(food.price),
            'images': [request.build_absolute_uri(img.image.url) for img in food.images.all()],
            'options': [opt.option for opt in food.options.all()],
            'created_at': food.created_at.isoformat(),
        }
        food_list.append(food_data)
    
    return JsonResponse({
        'success': True,
        'foods': food_list,
        'count': len(food_list),
        'timestamp': timezone.now().isoformat()
    })

# Offers API
def offers_api(request):
    offers = Offer.objects.filter(is_active=True).order_by("-created_at")
    data = []
    
    for offer in offers:
        offer_data = {
            'id': offer.id,
            'title': offer.title,
            'description': offer.description,
            'discount': str(offer.discount) if offer.discount else None,
            'image': request.build_absolute_uri(offer.image.url) if offer.image else None,
            'start_date': offer.start_date.strftime("%Y-%m-%d") if offer.start_date else None,
            'end_date': offer.end_date.strftime("%Y-%m-%d") if offer.end_date else None,
            'is_active': offer.is_active,
            'created_at': offer.created_at.isoformat(),
        }
        data.append(offer_data)
    
    return JsonResponse({
        'success': True,
        'offers': data,
        'count': len(data)
    })

# API endpoint for JSON offers list
def api_offers_list(request):
    offers = Offer.objects.filter(is_active=True).order_by('-created_at')
    offer_list = []
    
    for offer in offers:
        offer_data = {
            'id': offer.id,
            'title': offer.title,
            'description': offer.description,
            'discount': str(offer.discount) if offer.discount else None,
            'image': request.build_absolute_uri(offer.image.url) if offer.image else None,
            'start_date': offer.start_date.isoformat() if offer.start_date else None,
            'end_date': offer.end_date.isoformat() if offer.end_date else None,
            'is_active': offer.is_active,
            'created_at': offer.created_at.isoformat(),
        }
        offer_list.append(offer_data)
    
    return JsonResponse({
        'success': True,
        'offers': offer_list,
        'count': len(offer_list),
        'timestamp': timezone.now().isoformat()
    })

# User food list view
def food_list_user(request):
    foods = Food.objects.prefetch_related("images", "options").all()
    offers = Offer.objects.filter(is_active=True).order_by('-start_date')
    return render(request, "mess/user_list.html", {
        "foods": foods,
        "offers": offers,
        "now": timezone.now().date()
    })

# Add Offer
@csrf_exempt
def add_offer(request):
    if request.method == 'POST':
        try:
            title = request.POST.get('title')
            description = request.POST.get('description', '')
            discount = request.POST.get('discount') or None
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            image = request.FILES.get('image')
            is_active = request.POST.get('is_active', 'true') == 'true'

            # Validate required fields
            if not title:
                return JsonResponse({'success': False, 'message': 'Title is required'}, status=400)
            
            # Parse dates
            start_date_obj = None
            end_date_obj = None
            
            if start_date:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            if end_date:
                end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Create offer
            offer = Offer.objects.create(
                title=title,
                description=description,
                discount=discount,
                start_date=start_date_obj,
                end_date=end_date_obj,
                image=image,
                is_active=is_active
            )
            
            return JsonResponse({
                'success': True,
                'id': offer.id,
                'title': offer.title,
                'description': offer.description,
                'discount': offer.discount,
                'start_date': offer.start_date.isoformat() if offer.start_date else None,
                'end_date': offer.end_date.isoformat() if offer.end_date else None,
                'image': request.build_absolute_uri(offer.image.url) if offer.image else None,
                'is_active': offer.is_active,
                'message': 'Offer created successfully'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=400)

# Delete Offer
@csrf_exempt
def delete_offer(request, offer_id):
    if request.method == 'POST':
        try:
            offer = Offer.objects.get(pk=offer_id)
            offer.delete()
            return JsonResponse({'success': True, 'message': 'Offer deleted successfully'})
        except Offer.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Offer not found'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=400)

# Edit / Update Offer
@csrf_exempt
def edit_offer(request, offer_id):
    try:
        offer = get_object_or_404(Offer, pk=offer_id)
        
        if request.method == 'POST':
            title = request.POST.get('title')
            description = request.POST.get('description', '')
            discount = request.POST.get('discount') or None
            start_date = request.POST.get('start_date')
            end_date = request.POST.get('end_date')
            image = request.FILES.get('image')
            is_active = request.POST.get('is_active', 'true') == 'true'

            # Validate required fields
            if not title:
                return JsonResponse({'success': False, 'message': 'Title is required'}, status=400)
            
            # Update offer
            offer.title = title
            offer.description = description
            offer.discount = discount
            offer.is_active = is_active
            
            # Parse and update dates
            if start_date:
                offer.start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            if end_date:
                offer.end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if image:
                offer.image = image
            
            offer.save()

            return JsonResponse({
                'success': True,
                'id': offer.id,
                'title': offer.title,
                'description': offer.description,
                'discount': offer.discount,
                'start_date': offer.start_date.isoformat() if offer.start_date else None,
                'end_date': offer.end_date.isoformat() if offer.end_date else None,
                'image': request.build_absolute_uri(offer.image.url) if offer.image else None,
                'is_active': offer.is_active,
                'message': 'Offer updated successfully'
            })
            
        return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=400)
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=500)