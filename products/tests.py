from django.test import TestCase
from django.urls import reverse

from products.forms import ProductForm
from products.models import Product


class ProductFormTests(TestCase):
    def test_product_form_allows_blank_rating_and_sold(self):
        form = ProductForm(data={
            'name': 'Test Produk',
            'slug': 'test-produk',
            'category': 'kaos',
            'jenis_jual': 'pcs',
            'tipe_produk': 'ready_stock',
            'harga_eceran': '10000',
            'harga_grosir': '9000',
            'old_price': '12000',
            'color': 'Red',
            'sizes': '2T',
            'rentang_usia': '1-2',
            'lingkar_dada': '40',
            'panjang_badan': '50',
            'panjang_celana': '40',
            'status_ready': 'on',
            'is_promo': 'on',
            'description': 'Deskripsi',
            'promo_text': 'Promo',
            'stock': '5',
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_seller_product_form_excludes_rating_and_sold_fields(self):
        form = ProductForm()

        self.assertNotIn('rating', form.fields)
        self.assertNotIn('sold', form.fields)


class ProductCatalogSlideTests(TestCase):
    def test_product_catalog_page_is_accessible(self):
        response = self.client.get(reverse('products'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Produk Unggulan')

    def test_pagination_links_preserve_search_and_category_filters(self):
        for index in range(15):
            Product.objects.create(
                name=f'Produk Uji {index}',
                slug=f'produk-uji-{index}',
                category='kaos',
                harga_eceran=10000 + index,
                is_active=True,
            )

        response = self.client.get(reverse('products'), {'q': 'Produk Uji', 'category': 'kaos', 'page': 2})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertContains(response, 'page=1')
        self.assertContains(response, 'page=3')
        self.assertContains(response, 'q=Produk+Uji')
        self.assertContains(response, 'category=kaos')

    def test_product_detail_page_renders_color_variants(self):
        product = Product.objects.create(
            name='Kaos Anak Warna',
            slug='kaos-anak-warna',
            category='kaos',
            harga_eceran=50000,
            stock=10,
            color='Blue',
            is_active=True,
            variants=[
                {
                    'color': 'Blue',
                    'name': 'Blue',
                    'price': 50000,
                    'stock': 10,
                    'image': '/media/products/blue.jpg',
                    'gallery': ['/media/products/blue.jpg'],
                    'is_default': True,
                },
                {
                    'color': 'Pink',
                    'name': 'Pink',
                    'price': 55000,
                    'stock': 6,
                    'image': '/media/products/pink.jpg',
                    'gallery': ['/media/products/pink.jpg'],
                },
            ],
        )

        response = self.client.get(reverse('product_detail', kwargs={'pk': product.pk}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-variant-color="Blue"')
        self.assertContains(response, 'Warna:')
