from flask_jwt_extended import jwt_required

from app import app,db
from flask import jsonify, request

from models import Category

def category_to_dict(category):
    # Handle list or query results
    if isinstance(category, list):
        return list(map(category_to_dict, category))
    if not category:
        return None

    # Automatically map all columns (no manual fields)
    return {c.name: getattr(category, c.name) for c in category.__table__.columns}

@app.get("/categories")
@jwt_required()
def get_all_categories():
    try:
        categories = Category.query.all()
        if len(categories) == 0:
            return jsonify({
                "message": "No category found",
                "status": 404,
                "data": []
            })
        categories_data = category_to_dict(categories)
        return jsonify({
            "message": "Successful",
            "status": 200,
            "data": categories_data
        })
    except Exception as e:
        return jsonify({
            "message" : "Category not found",
            "status": 500,
            "error" : str(e)
            })
@app.get("/categories/<int:category_id>")
@jwt_required()
def get_category_by_id(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found",
                "status": 404
            })
        categories_data = category_to_dict(category)
        return jsonify({
            "message": "Category Fetched Successfully.",
            "status": 200,
            "data": categories_data
        })
    except Exception as e:
        return jsonify({
            "message" : "Category not found",
            "status": 404,
            "error" : str(e)
        })

@app.post("/categories/create")
@jwt_required()
def create_category():
    try:
        data = request.form or request.get_json(silent=True) or {}
        if not data:
            return jsonify({
                "message": "No data provided.",
                "status": 400,
            })
        if not data.get('category_name'):
            return jsonify({
                "message": "Category name is required.",
            })

        if Category.query.filter_by(category_name=data.get('category_name')).first():
            return jsonify({
                "message": "Category already exists.",
                "status": 400,
            })

        category = Category(
            category_name = data.get('category_name'),
            description = data.get('description')
        )

        db.session.add(category)
        db.session.commit()
        categories_data = Category.query.get(category.id)
        return jsonify({
            "message": "Category created successfully.",
            "status": 201,
            "data": category_to_dict(categories_data)
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message" : "Something went wrong",
            "status": 500,
            "error" : str(e)
        })

@app.delete("/categories/<int:category_id>")
@jwt_required()
def delete_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found",
                "status": 404
            })
        db.session.delete(category)
        db.session.commit()
        return jsonify({
            "message": "Category deleted successfully.",
            "status": 200,
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message" : "Something went wrong",
            "status": 500,
            "error" : str(e)
        })

@app.put("/categories/<int:category_id>")
@jwt_required()
def update_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found",
                "status": 404
            })
        data = request.form or request.get_json(silent=True) or {}
        if not data:
            return jsonify({
                "message": "No data provided.",
            })
        category_name = data.get("category_name")
        description = data.get("description")
        if description:
            category.description = description
        if category_name:
            category_exists = Category.query.filter_by(category_name=category_name).first()
            if category_exists and category_exists.id != category.id:
                return jsonify({
                    "message": "Category already exists.",
                    "status": 400,
                })
            category.category_name = category_name
        db.session.commit()
        categories_data = Category.query.get(category.id)
        return jsonify({
            "message": "Category updated successfully.",
            "status": 200,
            "data": category_to_dict(categories_data)
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message" : "Something went wrong",
            "status": 500,
            "error" : str(e)
        })