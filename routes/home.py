from flask_jwt_extended import jwt_required

from app import app,db

@app.get('/home')
@jwt_required()
def home():
    return "This is the home page"