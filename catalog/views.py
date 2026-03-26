import json

from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Category, Product
from .forms import CategoryForm, ProductForm


def home(request):
    query = request.GET.get('q', '').strip()
    active_tab = request.GET.get('tab', 'categories')

    categories = Category.objects.filter(is_active=True)
    products = Product.objects.select_related('category').filter(is_active=True)

    if query:
        categories = categories.filter(name__icontains=query)
        products = products.filter(name__icontains=query)

    context = {
        'query': query,
        'active_tab': active_tab if active_tab in {'categories', 'products'} else 'categories',
        'categories': categories,
        'products': products,
        'categories_count': categories.count(),
        'products_count': products.count(),
    }
    return render(request, 'catalog/home.html', context)


def category_list(request):
    query = request.GET.get('q', '')
    categories = Category.objects.all()

    if query:
        categories = categories.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    context = {
        'categories': categories,
        'query': query
    }
    return render(request, 'catalog/categories/list.html', context)


def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Категория успешно создана')
            return redirect('catalog:category_list')
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = CategoryForm()

    context = {
        'form': form,
        'title': 'Добавить категорию'
    }
    return render(request, 'catalog/categories/form.html', context)


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Категория успешно обновлена')
            return redirect('catalog:category_list')
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = CategoryForm(instance=category)

    context = {
        'form': form,
        'category': category,
        'title': f'Редактировать: {category.name}'
    }
    return render(request, 'catalog/categories/form.html', context)


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':
        if category.products.exists():
            messages.error(request,
                           f'Нельзя удалить категорию "{category.name}". '
                           f'В ней {category.product_set.count()} товаров')
        else:
            category.delete()
            messages.success(request, 'Категория успешно удалена')
        return redirect('catalog:category_list')

    context = {
        'category': category,
        'products_count': category.products.count()
    }
    return render(request, 'catalog/categories/confirm_delete.html', context)


@require_POST
def category_reorder(request):
    try:
        payload = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

    category_ids = payload.get('category_ids')
    if not isinstance(category_ids, list) or not category_ids:
        return JsonResponse({'error': 'category_ids must be a non-empty list'}, status=400)

    categories = list(Category.objects.filter(id__in=category_ids))
    if len(categories) != len(category_ids):
        return JsonResponse({'error': 'Some categories were not found'}, status=400)

    category_map = {category.id: category for category in categories}
    updated_categories = []

    for position, category_id in enumerate(category_ids, start=1):
        category = category_map.get(category_id)
        if category is None:
            return JsonResponse({'error': 'Duplicate category ids are not allowed'}, status=400)
        category.position = position
        updated_categories.append(category)
        del category_map[category_id]

    with transaction.atomic():
        Category.objects.bulk_update(updated_categories, ['position'])

    return JsonResponse({'success': True})

def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    sort = request.GET.get('sort', 'name')

    products = Product.objects.select_related('category').all()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )
    if category_id:
        products = products.filter(category_id=category_id)

    sort_options = {
        'name': 'name',
        'price': 'price',
        'price_desc': '-price',
        'created_at': '-created_at',
        'stock': 'stock'
    }
    products = products.order_by(sort_options.get(sort, 'name'))

    paginator = Paginator(products, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(is_active=True)

    context = {
        'products': page_obj,
        'categories': categories,
        'query': query,
        'category_id': category_id,
        'sort': sort,
        'total_count': products.count()
    }
    return render(request, 'catalog/products/list.html', context)


def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар успешно создан')
            return redirect('catalog:product_list')
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = ProductForm()

    context = {
        'form': form,
        'title': 'Добавить товар'
    }
    return render(request, 'catalog/products/form.html', context)


def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар успешно обновлен')
            return redirect('catalog:product_list')
        else:
            messages.error(request, 'Исправьте ошибки в форме')
    else:
        form = ProductForm(instance=product)

    context = {
        'form': form,
        'product': product,
        'title': f'Редактировать: {product.name}'
    }
    return render(request, 'catalog/products/form.html', context)


def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Товар "{product_name}" удален')
        return redirect('catalog:product_list')

    context = {
        'product': product
    }
    return render(request, 'catalog/products/confirm_delete.html', context)

def category_check_slug(request):
    slug = request.GET.get('slug', '')
    exists = Category.objects.filter(slug=slug).exists()
    return JsonResponse({'exists': exists})


def product_check_slug(request):
    slug = request.GET.get('slug', '')
    exists = Product.objects.filter(slug=slug).exists()
    return JsonResponse({'exists': exists})
