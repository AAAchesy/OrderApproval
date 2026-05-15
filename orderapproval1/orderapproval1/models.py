from django.db import models

class Order(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    customer = models.CharField(max_length=200)
    address = models.CharField(max_length=300, blank=True, default='')
    phone = models.CharField(max_length=60, blank=True, default='')
    ship_date = models.DateField(null=True, blank=True)
    amount = models.IntegerField(default=0)
    status = models.IntegerField(default=0)
    items = models.JSONField(default=list)
    attachments = models.JSONField(default=list)
    history = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.id} - {self.customer}"

    def to_dict(self):
        return {
            'id': self.id,
            'customer': self.customer,
            'address': self.address,
            'phone': self.phone,
            'ship_date': self.ship_date.isoformat() if self.ship_date else None,
            'amount': self.amount,
            'status': self.status,
            'items': self.items,
            'attachments': self.attachments,
            'history': self.history,
            'created_at': self.created_at.timestamp() if self.created_at else None
        }
