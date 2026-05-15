import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'orderapproval1.settings')
django.setup()

from orderapproval1.models import Order

# 查看当前数据库中的所有状态
print("=== 清理前的数据统计 ===")
all_orders = Order.objects.all()
print(f"总订单数: {all_orders.count()}")

status_counts = {}
for o in all_orders:
    s = o.status
    status_counts[s] = status_counts.get(s, 0) + 1
print(f"各状态数量: {status_counts}")

# 删除状态为 1 和 2 的数据（待生产处理和待仓库处理）
# 保留 status 为 3,4,5,6,7,8 的数据
deleted = Order.objects.filter(status__in=[1, 2]).delete()
print(f"\n已删除状态为 1 和 2 的记录: {deleted[0]} 条")

# 再次统计
remaining = Order.objects.all()
print(f"\n=== 清理后的数据统计 ===")
print(f"剩余订单数: {remaining.count()}")

remaining_status_counts = {}
for o in remaining:
    s = o.status
    remaining_status_counts[s] = remaining_status_counts.get(s, 0) + 1
print(f"各状态数量: {remaining_status_counts}")
