import os

from dotenv import load_dotenv


load_dotenv()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')

    SQLALCHEMY_DATABASE_URI = (
        os.getenv('DATABASE_URI')
        or os.getenv('DB')
        or 'sqlite:///db.sqlite3'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DISK_TOKEN = os.getenv('DISK_TOKEN')