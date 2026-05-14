from django.db import models

class Order(models.Model):
    id = models.CharField(max_length=32, primary_key=True)
    customer = models.CharField(max_length=200)
    amount = models.IntegerField(default=0)
    status = models.IntegerField(default=0)
    items = models.JSONField(default=list)
    history = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.id} - {self.customer}"

    def to_dict(self):
        return {
            'id': self.id,
            'customer': self.customer,
            'amount': self.amount,
            'status': self.status,
            'items': self.items,
            'history': self.history,
            'created_at': self.created_at.timestamp() if self.created_at else None
        }
