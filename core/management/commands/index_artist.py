from django.core.management.base import BaseCommand
from core.api.v1.rag import index_personal_details

class Command(BaseCommand):
    help = "Index artist personal_details.txt into ChromaDB"

    def handle(self, *args, **kwargs):
        index_personal_details()
        self.stdout.write(self.style.SUCCESS("Artist details indexed successfully."))