from flask import jsonify, request
from flask_jwt_extended import jwt_required
from datetime import datetime, timedelta
from app import app,db
from models import Sale, Product, User, SaleDetail

def sale_detail_to_dict(detail):
    total_price = float(detail.unit_price) * detail.quantity
    return {
        "id": detail.id,
        "sale_id": detail.sale_id,
        "user_name": detail.sale.user.name if detail.sale and detail.sale.user else None,
        "product_name": detail.product.name if detail.product else None,
        "quantity": detail.quantity,
        "unit_price": float(detail.unit_price),
        "total_price": total_price,
        "created_at": detail.created_at.strftime("%Y-%m-%d %H:%M:%S")
    }

def sale_to_dict(sale):
    # Handle list of objects
    if isinstance(sale, list):
        return [sale_to_dict(s) for s in sale]

    if not sale:
        return None

    # Map all columns automatically
    result = {c.name: getattr(sale, c.name) for c in sale.__table__.columns}

    # Include related sale details
    if hasattr(sale, 'details'):
        result['details'] = [
            {c.name: getattr(d, c.name) for c in d.__table__.columns}
            for d in sale.details
        ]

    return result
@app.get('/sales')
@jwt_required()
def get_all_sales():  # <- Unique function name
    try:
        sales = Sale.query.all()
        if not sales:
            return jsonify({
                "message": "No sales yet",
                "status": 404,
                "data": []
            }), 404

        return jsonify({
            "message": "Sales fetched successfully",
            "status": 200,
            "data": sale_to_dict(sales)
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.get('/sales/<int:sale_id>')
@jwt_required()
def get_sale_by_id(sale_id):
    try:
        sale = Sale.query.get(sale_id)
        if not sale:
            return jsonify({
                "message": "Sale not found",
                "status": 404,
            })
        return jsonify({
            "message": "Sale fetched successfully",
            "status": 200,
            "data": sale_to_dict(sale)
        })
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        })

@app.get('/users/<int:user_id>/sales')
@jwt_required()
def get_sales_by_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                "message": "User not found",
                "status": 404
            }), 404

        # Fetch all sales for this user
        sales = Sale.query.filter_by(user_id=user_id).all()
        if not sales:
            return jsonify({
                "message": "No sales found for this user",
                "status": 404,
                "data": []
            }), 404

        return jsonify({
            "message": f"Sales Fetched Successfully",
            "status": 200,
            "data": sale_to_dict(sales)
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/sales/create')
@jwt_required()
def create_sale():
    try:
        data = request.get_json(silent=True) or {}
        user_id = data.get('user_id')
        items = data.get('items')  # list of {product_id, quantity}

        if not user_id:
            return jsonify({"message": "User ID is required.", "status": 400}), 400
        if not items or not isinstance(items, list):
            return jsonify({"message": "Items list is required.", "status": 400}), 400

        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found.", "status": 404}), 404

        total_amount = 0
        sale_details_data = []

        # Validate each item and calculate total
        for item in items:
            product_id = item.get('product_id')
            quantity = item.get('quantity')

            if not product_id:
                return jsonify({
                    "message": "Product ID is required."
                })
            if not quantity:
                return jsonify({
                    "message": "Quantity is required."
                })
            product = Product.query.get(product_id)
            if not product:
                return jsonify({"message": f"Product ID {product_id} not found.", "status": 404}), 404
            if product.stock < quantity:
                return jsonify({"message": f"Not enough stock for {product.product_name}.", "status": 400}), 400

            unit_price = float(product.price)
            subtotal = unit_price * quantity
            total_amount += subtotal

            sale_details_data.append({
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price
            })

        # Create Sale
        sale = Sale(user_id=user_id, total_amount=total_amount)
        db.session.add(sale)
        db.session.flush()  # get sale.id

        # Create SaleDetails and update stock
        for detail in sale_details_data:
            sale_detail = SaleDetail(
                sale_id=sale.id,
                product_id=detail['product'].id,
                quantity=detail['quantity'],
                unit_price=detail['unit_price']
            )
            db.session.add(sale_detail)
            detail['product'].stock -= detail['quantity']

        db.session.commit()
        sale_data = Sale.query.get(sale.id)
        return jsonify({
            "message": "Sale created successfully.",
            "status": 201,
            "data": sale_to_dict(sale_data)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "status": 500, "error": str(e)}), 500

@app.delete('/sales/<int:sale_id>')
@jwt_required()
def delete_sale(sale_id):
    try:
        sale = Sale.query.get(sale_id)
        if not sale:
            return jsonify({"message": "Sale not found", "status": 404}), 404

        # Restore product stock
        for detail in sale.details:
            product = Product.query.get(detail.product_id)
            if product:
                product.stock += detail.quantity

        db.session.delete(sale)
        db.session.commit()

        return jsonify({
            "message": "Sale deleted successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "status": 500, "error": str(e)}), 500

@app.route("/sales/report", methods=["GET"])
def get_sales_report():
    try:
        # Get filter type: day, week, month
        report_type = request.args.get("type", "day").lower()

        # Base query
        query = (
            db.session.query(
                SaleDetail.id.label("sale_detail_id"),
                User.user_name.label("user_name"),
                Product.product_name.label("product_name"),
                SaleDetail.quantity.label("quantity"),
                SaleDetail.unit_price.label("unit_price"),
                (SaleDetail.quantity * SaleDetail.unit_price).label("total_price"),
                Sale.created_at.label("sale_date")
            )
            .join(Sale, Sale.id == SaleDetail.sale_id)
            .join(User, User.id == Sale.user_id)
            .join(Product, Product.id == SaleDetail.product_id)
        )

        # Date filter
        now = datetime.now()

        if report_type == "day":
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif report_type == "week":
            start_date = now - timedelta(days=now.weekday())  # Monday
        elif report_type == "month":
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            return jsonify({
                "error": "Invalid report type. Use 'day', 'week', or 'month'.",
                "status": 400
            }), 400

        query = query.filter(Sale.created_at >= start_date)

        # Execute query
        results = query.order_by(Sale.created_at.desc()).all()

        # Format JSON response
        data = [
            {
                "sale_detail_id": r.sale_detail_id,
                "user_name": r.user_name,
                "product_name": r.product_name,
                "quantity": int(r.quantity),
                "unit_price": float(r.unit_price),
                "total_price": float(r.total_price),
                "sale_date": r.sale_date.strftime("%Y-%m-%d %H:%M:%S")
            }
            for r in results
        ]

        total_sum = sum(float(r.total_price) for r in results)

        return jsonify({
            "message": f"Sales report by {report_type} fetched successfully.",
            "status": 200,
            "total_sales": len(data),
            "total_revenue": round(total_sum, 2),
            "data": data
        }), 200

    except Exception as e:
        return jsonify({
            "error": str(e),
            "message": "Something went wrong",
            "status": 500
        }), 500





