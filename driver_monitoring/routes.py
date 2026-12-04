from flask import Blueprint
from . import db, login_manager

main_blueprint = Blueprint('main', __name__)

@main_blueprint.route('/')
def home():
    return "Welcome to Driver Monitoring System"