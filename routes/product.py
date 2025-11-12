import os
import uuid

from flask_jwt_extended import jwt_required

from app import db,app
from flask import jsonify, request
from werkzeug.utils import secure_filename
from models import Product, Category

UPLOAD_FOLDER = os.path.join(os.getcwd(),'static', 'assets', 'images', 'products')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
MAX_SIZE = 2 * 1024 * 1024

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
def product_to_dict(product):
    # Handle list or query results
    if isinstance(product, list):
        return list(map(product_to_dict, product))
    if not product:
        return None

    # Automatically map all columns (no manual fields)
    return {c.name: getattr(product, c.name) for c in product.__table__.columns}
@app.get('/products')
@jwt_required()
def get_all_product():
    try:
        products = Product.query.all()
        if not products:
            return jsonify({
                'message': 'No products',
                "status": 404,
                "data": []
            }), 200
        return jsonify({
            "message": "Products Fetched Successfully.",
            "status": 200,
            "data": product_to_dict(products)
        })
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            'error': str(e)
        })

@app.get('/products/<int:product_id>')
@jwt_required()
def get_product_by_id(product_id):
    try:
        product = Product.query.get(product_id)
        if not product:
            return jsonify({
                "message": "Product Not Found",
                "status": 404,
            })
        return jsonify({
            "message": "Products Fetched Successfully.",
            "status": 200,
            "data": product_to_dict(product)
        })
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        })

@app.get('/categories/<int:category_id>/products')
@jwt_required()
def get_product_by_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found.",
                "status": 404
            }), 404
        products = Product.query.filter_by(category_id=category_id).all()
        if not products:
            return jsonify({
                "message": "No products found in this category.",
                "status": 404
            }), 404
        return jsonify({
            "message": f"Products fetched successfully.",
            "status": 200,
            "category": product_to_dict(category),
            "data": product_to_dict(products)
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        })

@app.post('/products/create')
@jwt_required()
def create_product():
    image_path = None
    try:
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image')
        if not data and not image_file:
            return jsonify({
                "message": "No data provided.",
            })
        # --- Validate required fields ---
        required_fields = ['product_name', 'category_id', 'price', 'stock']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "message": f"{field.replace('_', ' ').title()} is required.",
                    "status": 400
                }), 400

        product_name = data.get('product_name')
        category_id = data.get('category_id')
        description = data.get('description')
        price = data.get('price')
        stock = data.get('stock')


        # --- Check duplicate product name ---
        if Product.query.filter_by(product_name=product_name).first():
            return jsonify({
                "message": "Product already exists.",
                "status": 400
            }), 400

        # --- Validate category ---
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found.",
                "status": 404
            }), 404

        # --- Handle image upload ---
        image_filename = None
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({
                    "message": "Invalid image format. Only png, jpg, jpeg allowed.",
                    "status": 400
                }), 400

            # Check file size (2 MB limit)
            image_file.seek(0, os.SEEK_END)
            file_size = image_file.tell()
            image_file.seek(0)
            if file_size > MAX_SIZE:
                return jsonify({
                    "message": "Image size exceeds 2 MB limit.",
                    "status": 400
                }), 400

            # Generate a unique filename and save
            ext = image_file.filename.rsplit('.', 1)[1].lower()
            unique_name = f"{uuid.uuid4().hex}.{ext}"
            image_path = os.path.join(UPLOAD_FOLDER, secure_filename(unique_name))
            image_file.save(image_path)
            image_filename = unique_name

        # --- Create new product ---
        product = Product(
            product_name=product_name,
            category_id=category_id,
            description=description,
            price=price,
            stock=stock,
            image=image_filename
        )

        db.session.add(product)
        db.session.commit()

        product_data = Product.query.get(product.id)
        return jsonify({
            "message": "Product created successfully.",
            "status": 201,
            "data": product_to_dict(product_data)
        }), 201

    except Exception as e:
        db.session.rollback()

        # Remove image if DB transaction fails
        if image_path and os.path.exists(image_path):
            os.remove(image_path)

        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.put('/products/<int:product_id>')
@jwt_required()
def update_product(product_id):
    image_path = None
    try:
        product = Product.query.get(product_id)
        if not product:
            return jsonify({
                "message": "Product Not Found",
                "status": 404,
            }), 404

        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image')

        if not data and not image_file:
            return jsonify({
                "message": "No data provided.",
                "status": 400
            }), 400

        product_name = data.get('product_name')
        category_id = data.get('category_id')
        description = data.get('description')
        price = data.get('price')
        stock = data.get('stock')

        # ✅ Check product name duplication (ignore current one)
        if product_name:
            product_exists = Product.query.filter(
                Product.product_name == product_name,
                Product.id != product.id
            ).first()
            if product_exists:
                return jsonify({
                    "message": "Product already exists.",
                    "status": 400
                }), 400
            product.product_name = product_name

        # ✅ Check category
        if category_id:
            category = Category.query.get(category_id)
            if not category:
                return jsonify({
                    "message": "Category not found.",
                    "status": 404
                }), 404
            product.category_id = category_id

        # ✅ Update other fields
        if description:
            product.description = description
        if price:
            product.price = price
        if stock:
            product.stock = stock

        # ✅ Handle image upload (optional)
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({
                    "message": "Invalid image format. Only png, jpg, jpeg allowed.",
                    "status": 400
                }), 400

            image_file.seek(0, os.SEEK_END)
            file_size = image_file.tell()
            image_file.seek(0)
            if file_size > MAX_SIZE:
                return jsonify({
                    "message": "Image size exceeds 2MB limit.",
                    "status": 400
                }), 400

            # Remove old image
            if product.image:
                old_path = os.path.join(UPLOAD_FOLDER, product.image)
                if os.path.exists(old_path):
                    os.remove(old_path)

            # Save new image
            ext = image_file.filename.rsplit('.', 1)[1].lower()
            unique_name = f"{uuid.uuid4().hex}.{ext}"
            image_path = os.path.join(UPLOAD_FOLDER, secure_filename(unique_name))
            image_file.save(image_path)
            product.image = unique_name

        db.session.commit()
        product_data = Product.query.get(product.id)

        return jsonify({
            "message": "Product updated successfully.",
            "status": 200,
            "data": product_to_dict(product_data)
        }), 200

    except Exception as e:
        db.session.rollback()
        # Clean up uploaded image if failure
        if image_path and os.path.exists(image_path):
            os.remove(image_path)
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.delete('/products/<int:product_id>')
@jwt_required()
def delete_product(product_id):
    image_path = None
    try:
        product = Product.query.get(product_id)
        if not product:
            return jsonify({
                "message": "Product not found.",
                "status": 404
            }), 404

        # --- Store image path (to delete after DB commit) ---
        if product.image:
            image_path = os.path.join(UPLOAD_FOLDER, product.image)

        # --- Delete product from database first ---
        db.session.delete(product)
        db.session.commit()

        # --- Delete image after DB commit succeeds ---
        if image_path and os.path.exists(image_path):
            try:
                os.remove(image_path)
            except Exception as img_err:
                # Log or return warning if needed
                print(f"Warning: Failed to delete image: {img_err}")

        return jsonify({
            "message": "Product deleted successfully.",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500


