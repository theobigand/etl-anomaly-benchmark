"""Local single-user settings. Secrets come from the environment; nothing leaves the machine."""

import os

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI = "sqlite:////app/superset_home/superset.db?check_same_thread=false"
TALISMAN_ENABLED = False  # plain HTTP on 127.0.0.1
SCARF_ANALYTICS = False
