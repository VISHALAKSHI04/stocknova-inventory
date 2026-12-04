from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField("Product code", max_length=40, unique=True)
    category = models.CharField(max_length=80)
    cost_price = models.DecimalField("Purchase price", max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField("Quantity in stock", default=0)
    minimum_stock = models.PositiveIntegerField("Minimum stock level", default=5)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def stock_status(self):
        if self.quantity <= 0:
            return "out"
        if self.quantity <= self.minimum_stock:
            return "low"
        return "ok"

    @property
    def stock_value(self):
        return self.quantity * self.cost_price
