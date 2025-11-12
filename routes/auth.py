import uuid

from app import app, db,jwt
from flask import request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt
from werkzeug.security import check_password_hash, generate_password_hash
from models import User, PasswordReset

blacklist = set()
@jwt.token_in_blocklist_loader
def check_if_token_in_blacklist(jwt_header, jwt_payload):
    return jwt_payload["jti"] in blacklist

def user_to_dict(user):
    if not user:
        return None
    data = {c.name: getattr(user, c.name) for c in user.__table__.columns}
    data.pop('password', None)  # Hide password in response
    return data
@app.post('/login')
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "No data provided."}), 400

        email = data.get('email')
        password = data.get('password')

        if not email:
            return jsonify({"message": "Email is required."})
        if not password:
            return jsonify({"message": "Password is required."})

        # Find user
        user_found = User.query.filter_by(email=email).first()
        if not user_found or not check_password_hash(user_found.password, password):
            return jsonify({"message": "Invalid email or password."}), 401

        # Additional claims for JWT
        additional_claims = {
            "user_name": user_found.user_name,
            "email": user_found.email,
        }

        access_token = create_access_token(identity=str(user_found.id), additional_claims=additional_claims)

        return jsonify({
            "message": "Login successful",
            "access_token": access_token,
            "data": user_to_dict(user_found),
            "status": 200
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/register')
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "No data provided."}), 400

        required_fields = ['user_name', 'email', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "message": f"{field.replace('_', ' ').title()} is required."
                }), 400

        email = data.get('email')
        user_name = data.get('user_name')
        password = data.get('password')

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            return jsonify({"message": "Email already exists."}), 400

        # Create new user
        user = User(
            user_name=user_name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()
        user_data = User.query.filter_by(email=email).first()
        return jsonify({
            "message": "Register successful",
            "status": 201,
            "data": user_to_dict(user_data),
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/logout')
@jwt_required()
def logout():
    try:
        jti = get_jwt()["jti"]
        blacklist.add(jti)
        return jsonify({
            "message": "Access Token revoked successfully",
            "status": 200
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post("/request-reset-password")
def request_reset_password():
    try:
        data = request.get_json()
        email = data.get("email")
        if not email:
            return jsonify({"message": "Email is required."}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"message": "User not found."}), 404

        # Generate unique token
        token = str(uuid.uuid4())

        # Create password reset record
        reset = PasswordReset(
            email=email,
            token=token
        )

        db.session.add(reset)
        db.session.commit()

        # For testing, we return the token in JSON
        # In production, send this token via email
        return jsonify({
            "message": "Password reset token generated successfully",
            "token": token,
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "error": str(e), "status": 500}), 500

@app.post("/reset-password")
def reset_password():
    try:
        data = request.get_json()
        token = data.get("token")
        new_password = data.get("new_password")

        if not token:
            return jsonify({"message": "Token is required."})
        if not new_password:
            return jsonify({"message": "New Password is required."})

        # Find the password reset record by token
        reset_record = PasswordReset.query.filter_by(token=token).first()
        if not reset_record:
            return jsonify({"message": "Invalid token."}), 400

        user = User.query.filter_by(email=reset_record.email).first()
        if not user:
            return jsonify({"message": "User not found."}), 404

        # Update the user password
        user.password = generate_password_hash(new_password)

        # Optionally, delete the used token
        db.session.delete(reset_record)

        db.session.commit()

        return jsonify({
            "message": "Password reset successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "error": str(e), "status": 500}), 500

