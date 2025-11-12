from flask_jwt_extended import jwt_required
from app import app,db
from werkzeug.security import generate_password_hash
from flask import jsonify, request
from models import User


def user_to_dict(user):
    # Handle list or query results
    if isinstance(user, list):
        return list(map(user_to_dict, user))
    if not user:
        return None

    # Automatically map all columns (no manual fields)
    return {c.name: getattr(user, c.name) for c in user.__table__.columns}

@app.get("/users")
@jwt_required()
def get_all_user():
    try:
        users = User.query.all()

        if not users:
            return jsonify({
                "message": "No users found.",
                "status": 404
            }), 404

        user_list = user_to_dict(users)

        return jsonify({
            "message": "Users fetched successfully.",
            "status": 200,
            "data": user_list
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.get('/users/<int:user_id>')
@jwt_required()
def get_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                "message": "User not found.",
                "status": 404
            }), 404
        user_data = user_to_dict(user)
        return jsonify({
            "message": "User fetched successfully.",
            "status": 200,
            "data": user_data
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/users/create')
@jwt_required()
def create_user():
    try:
        data = request.form or request.get_json(silent=True) or {}
        if not data:
            return jsonify({
                "message": "No data provided."
            })
        required_fields = ['user_name', 'email', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "message": f"{field.replace('_', ' ').title()} is required.",
                    "status": 400,
                }), 400
        if User.query.filter_by(email=data['email']).first():
            return jsonify({
                "message": "Email is already registered."
            })

        user = User(
            user_name=data['user_name'],
            email=data['email'],
            password=generate_password_hash(data['password'])
        )

        db.session.add(user)
        db.session.commit()
        user_data = User.query.get(user.id)
        return jsonify({
            "message": "User Created Successfully.",
            "status" : 200,
            "data" : user_to_dict(user_data)
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong.",
            "status" : 500,
            "error" : str(e)
        }),500

@app.put('/users/<int:user_id>')
@jwt_required()
def update_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                "message": "User not found.",
                "status" : 404,
            }),404
        data = request.form or request.get_json(silent=True) or {}
        if not data:
            return jsonify({
                "message": "No data provided.",
            })
        user_name = data.get('user_name')
        email = data.get('email')
        if user_name:
            user.user_name = user_name
        if email:
            # Check if the email exists and belongs to a different user
            existing_user = User.query.filter_by(email=email).first()
            if existing_user and existing_user.id != user.id:
                return jsonify({
                    "message": "Email is already registered by another user.",
                    "status": 400
                }), 400
            user.email = email
        db.session.commit()
        user_data = User.query.get(user.id)
        return jsonify({
            "message": "User Updated Successfully.",
            "status" : 200,
            "data" : user_to_dict(user_data)
        }),200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong.",
            "status" : 500,
            "error" : str(e)
        }),500

@app.delete('/users/<int:user_id>')
@jwt_required()
def delete_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                "message": "User not found.",
                "status" : 404,
            }),404
        db.session.delete(user)
        db.session.commit()
        return jsonify({
            "message": "User Deleted Successfully.",
            "status" : 200
        }),200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong.",
            "status" : 500,
            "error" : str(e)
        }),500




