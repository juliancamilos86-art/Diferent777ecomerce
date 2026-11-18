from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from catalog.models import Category, Product

from .models import PaginaInformativa


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 1.0

    def items(self):
        return ["core:home", "catalog:category_list"]

    def location(self, item):
        return reverse(item)


class CategorySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Category.objects.all()


class ProductSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return Product.objects.filter(is_active=True)


class PaginaSitemap(Sitemap):
    changefreq = "yearly"
    priority = 0.3

    def items(self):
        return PaginaInformativa.objects.filter(activa=True)


SITEMAPS = {
    "static": StaticSitemap,
    "categorias": CategorySitemap,
    "productos": ProductSitemap,
    "paginas": PaginaSitemap,
}
