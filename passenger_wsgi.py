import sys
import os

# Ruta del proyecto
project_home = os.path.dirname(__file__)
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Importar la aplicación Flask
from app import app as application
