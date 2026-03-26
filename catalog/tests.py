import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from catalog.forms import ProductForm
from catalog.models import Category


@pytest.mark.django_db
def test_category_reorder_updates_positions(client):
    first = Category.objects.create(name="Первая")
    second = Category.objects.create(name="Вторая")
    third = Category.objects.create(name="Третья")

    response = client.post(
        reverse("catalog:category_reorder"),
        data=json.dumps({"category_ids": [third.id, first.id, second.id]}),
        content_type="application/json",
    )

    assert response.status_code == 200

    first.refresh_from_db()
    second.refresh_from_db()
    third.refresh_from_db()

    assert third.position == 1
    assert first.position == 2
    assert second.position == 3


@pytest.mark.django_db
def test_home_page_shows_categories_and_products(client):
    category = Category.objects.create(name="Ноутбуки", description="Категория ноутбуков")
    category.products.create(name="MacBook Air", price=1000, slug="macbook-air", stock=3)

    response = client.get(reverse("catalog:home"))

    assert response.status_code == 200
    assert category in response.context["categories"]
    assert response.context["products_count"] == 1


@pytest.mark.django_db
def test_home_page_searches_by_name(client):
    matched_category = Category.objects.create(name="Смартфоны")
    other_category = Category.objects.create(name="Планшеты")
    matched_category.products.create(name="iPhone 16", price=1000, slug="iphone-16", stock=2)
    other_category.products.create(name="iPad Air", price=900, slug="ipad-air", stock=1)

    response = client.get(reverse("catalog:home"), {"q": "phone", "tab": "products"})

    categories = list(response.context["categories"])
    products = list(response.context["products"])

    assert response.status_code == 200
    assert categories == []
    assert len(products) == 1
    assert products[0].name == "iPhone 16"


@pytest.mark.django_db
def test_category_list_uses_saved_order(client):
    second = Category.objects.create(name="Вторая")
    first = Category.objects.create(name="Первая")

    second.position = 1
    first.position = 2
    second.save(update_fields=["position"])
    first.save(update_fields=["position"])

    response = client.get(reverse("catalog:category_list"))

    categories = list(response.context["categories"])
    assert [category.id for category in categories] == [second.id, first.id]


@pytest.mark.django_db
def test_product_form_accepts_existing_image_without_content_type():
    category = Category.objects.create(name="Категория")
    product = category.products.create(
        name="Товар",
        price=100,
        slug="tovar",
        image=SimpleUploadedFile("test.jpg", b"filecontent", content_type="image/jpeg"),
    )

    form = ProductForm(
        data={
            "name": "Товар",
            "category": category.pk,
            "description": "",
            "price": "100.00",
            "stock": 5,
            "is_active": "on",
        },
        instance=product,
    )

    assert form.is_valid(), form.errors
