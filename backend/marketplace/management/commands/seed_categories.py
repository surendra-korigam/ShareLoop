from django.core.management.base import BaseCommand
from marketplace.models import Category

class Command(BaseCommand):
    help = "Create starter ShareLoop categories"
    def handle(self, *args, **kwargs):
        data = [
            ("Books & Study", "📚"), ("Electronics", "💻"), ("Sports", "⚽"),
            ("Tools & DIY", "🛠️"), ("Transport", "🚲"), ("Photography", "📷"),
            ("Home & Kitchen", "🏠"), ("Other", "📦"),
        ]
        for name, icon in data:
            Category.objects.get_or_create(name=name, defaults={"icon": icon})
        self.stdout.write(self.style.SUCCESS("Starter categories created."))
