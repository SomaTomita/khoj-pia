"""Serve Khoj's real API routes on all interfaces, as docker-compose does (--host 0.0.0.0).
usage: m4_serve.py anonymous|auth PORT   Synthetic data only."""
import os, sys
os.environ.update({"DJANGO_SETTINGS_MODULE": "khoj.app.settings", "USE_EMBEDDED_DB": "true"})
import django
django.setup()
from django.core.management import call_command
call_command("migrate", interactive=False, verbosity=0)
import uvicorn
from fastapi import FastAPI
from khoj.configure import configure_middleware, configure_routes
from khoj.database.models import KhojUser, UserMemory
from khoj.utils import state

mode, port = sys.argv[1], int(sys.argv[2])
state.anonymous_mode = mode == "anonymous"
user, _ = KhojUser.objects.get_or_create(username="default", defaults={"email": "default@example.com"})
UserMemory.objects.filter(user=user).delete()
for t in ["I am 12 weeks pregnant", "I was diagnosed with type 2 diabetes", "My employer is Northwind Ltd"]:
    UserMemory.objects.create(user=user, raw=t, embeddings=[0.0] * 5)
app = FastAPI()
configure_routes(app)
configure_middleware(app)
uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
