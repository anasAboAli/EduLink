# PythonAnywhere WSGI setup

Use the deployed project directory as the source code path in the PythonAnywhere Web tab. The WSGI configuration should load the same `config.wsgi` module used by local Django.

Example WSGI file (replace the path and username):

```python
import os
import sys

project_home = "/home/yourusername/EduLink"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DB_ENGINE"] = "sqlite"
os.environ["DEBUG"] = "False"
os.environ["ALLOWED_HOSTS"] = "yourusername.pythonanywhere.com"
os.environ["SECRET_KEY"] = "replace-with-a-long-random-secret"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Use the Web tab to set the virtual environment path, static files mapping (`/static/` to the collected `staticfiles/` directory), and reload the app after changing code. Keep production secrets in environment settings and outside Git.
