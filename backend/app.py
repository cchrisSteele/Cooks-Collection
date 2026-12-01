import os
import re

from functools import wraps
from flask import Flask, request, jsonify, g, abort
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException

from database import user, book, entry
from database.core import db


# ========================================
# APPLICATION CONFIGURATION
# ========================================

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 256 * 1024

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[]
)

COOKIE = "cc_session"


# ========================================
# SECURITY
# ========================================

@app.before_request
def protect_origin():
    if request.method in ("POST", "PATCH", "DELETE"):
        origin = request.headers.get("Origin")

        allowed_origins = {
            os.getenv("APP_ORIGIN", "http://localhost:5173"),
            request.host_url.rstrip("/")
        }

        if origin and origin not in allowed_origins:
            abort(403, "Invalid origin")

        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            abort(403, "Cross-site request blocked")


# ========================================
# ERROR HANDLING
# ========================================

@app.errorhandler(400)
@app.errorhandler(401)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(429)
def error(exception):
    return jsonify(message=exception.description), exception.code


@app.errorhandler(Exception)
def unexpected(exception):
    if isinstance(exception, HTTPException):
        return jsonify(
            message=exception.description
        ), exception.code

    app.logger.exception("Request failed")

    return jsonify(message="Unexpected server error."), 500


# ========================================
# AUTHENTICATION MIDDLEWARE
# ========================================

def auth(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        session_token = request.cookies.get(COOKIE)

        g.user = user.current(session_token)

        if not g.user:
            abort(401, "Sign in required")

        return function(*args, **kwargs)

    return wrapped


# ========================================
# REQUEST VALIDATION HELPERS
# ========================================

def body():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        abort(400, "Expected a JSON object")

    return data


def string(data, key, limit=500, default="", required=False):
    value = data.get(key, default)

    if not isinstance(value, str):
        abort(400, "Invalid " + key)

    if len(value) > limit:
        abort(400, "Invalid " + key)

    if required and not value.strip():
        abort(400, "Invalid " + key)

    return value.strip()


def integer(data, key, default, minimum, maximum):
    value = data.get(key, default)

    if type(value) != int:
        abort(400, "Invalid " + key)

    if not minimum <= value <= maximum:
        abort(400, "Invalid " + key)

    return value


# ========================================
# SESSION MANAGEMENT
# ========================================

def signed(current_user):
    # Remove the previous session.
    user.logout(request.cookies.get(COOKIE))

    # Create a new session for the authenticated user.
    session_token = user.session(current_user["id"])

    response = jsonify(user=current_user)

    response.set_cookie(
        COOKIE,
        session_token,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "0") == "1",
        samesite="Lax",
        max_age=604800
    )

    return response


# ========================================
# AUTHENTICATION ROUTES
# ========================================

@app.get("/api/auth/me")
def me():
    session_token = request.cookies.get(COOKIE)
    current_user = user.current(session_token)

    return jsonify(user=current_user)


@app.post("/api/auth/register")
@limiter.limit("5/minute")
def register():
    data = body()

    name = string(data, "name", 100, required=True)
    email = string(data, "email", 254, required=True).lower()
    password = data.get("password")

    # Validate the email address.
    valid_email = re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+",
        email
    )

    # Validate the password.
    valid_password = (
        isinstance(password, str)
        and 8 <= len(password) <= 128
    )

    if not valid_email or not valid_password:
        abort(
            400,
            "Provide a valid email and password (8–128 characters)."
        )

    # Check if the email is already registered.
    existing_user = db().one(
        "SELECT user_id FROM users WHERE email=?",
        (email,)
    )

    if existing_user:
        abort(409, "Email already registered")

    # Register the user and create a session.
    new_user = user.register(name, email, password)

    return signed(new_user)


@app.post("/api/auth/login")
@limiter.limit("10/minute")
def login():
    data = body()

    email = string(data, "email", 254, required=True).lower()
    password = data.get("password")

    if not isinstance(password, str) or len(password) > 128:
        abort(400, "Invalid password")

    # Verify the user's credentials.
    current_user = user.login(email, password)

    if not current_user:
        abort(401, "Invalid email or password")

    return signed(current_user)


@app.post("/api/auth/logout")
def logout():
    session_token = request.cookies.get(COOKIE)

    user.logout(session_token)

    response = jsonify(ok=True)
    response.delete_cookie(COOKIE)

    return response


# ========================================
# RECIPE BOOK VALIDATION
# ========================================

def book_data(data):
    return {
        "title": string(
            data, "title", 100, required=True
        ),
        "description": string(
            data, "description", 2000
        ),
        "emoji": string(
            data, "emoji", 32, default="📖"
        )
    }


# ========================================
# RECIPE BOOK ROUTES
# ========================================

@app.route("/api/books", methods=["GET", "POST"])
@auth
def books():
    user_id = g.user["id"]

    # Retrieve all recipe books.
    if request.method == "GET":
        recipe_books = book.list_books(user_id)

        return jsonify(books=recipe_books)

    # Create a new recipe book.
    data = book_data(body())
    new_book = book.create(user_id, data)

    return jsonify(book=new_book), 201


@app.route(
    "/api/books/<bid>",
    methods=["GET", "PATCH", "DELETE"]
)
@auth
def one_book(bid):
    user_id = g.user["id"]
    current_book = book.get(user_id, bid)

    if not current_book:
        abort(404, "Book not found")

    # Delete the recipe book.
    if request.method == "DELETE":
        book.delete(user_id, bid)

        return "", 204

    # Update the recipe book.
    if request.method == "PATCH":
        changes = body()

        merged_data = {
            **current_book,
            **changes
        }

        current_book = book.update(
            user_id,
            bid,
            book_data(merged_data)
        )

    return jsonify(book=current_book)


# ========================================
# RECIPE VALIDATION
# ========================================

def recipe_data(data, user_id):

    # ------------------------------------
    # Basic recipe information
    # ------------------------------------

    result = {
        "bookId": string(
            data, "bookId", 100, required=True
        ),
        "title": string(
            data, "title", 100, required=True
        ),
        "subtitle": string(
            data, "subtitle", 200
        ),
        "description": string(
            data, "description", 5000
        ),
        "category": string(
            data, "category", 100, default="Other"
        ),
        "imageUrl": string(
            data, "imageUrl", 2000
        ),
        "notes": string(
            data, "notes", 5000
        )
    }

    # Verify that the recipe book belongs to the user.
    if not book.get(user_id, result["bookId"]):
        abort(404, "Book not found")

    # Validate the image URL.
    image_url = result["imageUrl"]

    if image_url and not image_url.startswith(
        ("https://", "http://")
    ):
        abort(400, "Invalid image URL")

    # ------------------------------------
    # Preparation and serving information
    # ------------------------------------

    result["prepMinutes"] = integer(
        data, "prepMinutes", 0, 0, 9999
    )

    result["cookMinutes"] = integer(
        data, "cookMinutes", 0, 0, 9999
    )

    result["servings"] = integer(
        data, "servings", 1, 1, 1000
    )

    # ------------------------------------
    # Ingredients
    # ------------------------------------

    ingredients = data.get("ingredientItems")

    # Support the older ingredients format.
    if ingredients is None:
        raw_ingredients = data.get("ingredients", [])

        if not isinstance(raw_ingredients, list):
            abort(400, "Invalid ingredients")

        ingredients = [
            {"name": ingredient}
            for ingredient in raw_ingredients
        ]

    if not isinstance(ingredients, list):
        abort(400, "Add 1–200 ingredients")

    if not 1 <= len(ingredients) <= 200:
        abort(400, "Add 1–200 ingredients")

    if not all(
        isinstance(ingredient, dict)
        for ingredient in ingredients
    ):
        abort(400, "Add 1–200 ingredients")

    validated_ingredients = []

    for ingredient in ingredients:
        validated_ingredients.append({
            "name": string(
                ingredient, "name", 300, required=True
            ),
            "quantity": string(
                ingredient, "quantity", 50
            ),
            "unit": string(
                ingredient, "unit", 50
            )
        })

    result["ingredientItems"] = validated_ingredients

    # ------------------------------------
    # Cooking instructions
    # ------------------------------------

    instructions = data.get("instructions")

    if not isinstance(instructions, list):
        abort(400, "Add 1–200 steps")

    if not 1 <= len(instructions) <= 200:
        abort(400, "Add 1–200 steps")

    validated_instructions = []

    for step in instructions:
        validated_step = string(
            {"step": step},
            "step",
            4000,
            required=True
        )

        validated_instructions.append(validated_step)

    result["instructions"] = validated_instructions

    # ------------------------------------
    # Favorite status
    # ------------------------------------

    is_favorite = data.get("isFavorite", False)

    if type(is_favorite) != bool:
        abort(400, "Invalid favorite")

    result["isFavorite"] = is_favorite

    return result


# ========================================
# RECIPE ROUTES
# ========================================

@app.route("/api/recipes", methods=["GET", "POST"])
@auth
def recipes():
    user_id = g.user["id"]

    # Retrieve all recipes.
    if request.method == "GET":
        user_recipes = entry.list_entries(user_id)

        return jsonify(recipes=user_recipes)

    # Create a new recipe.
    data = recipe_data(body(), user_id)
    new_recipe = entry.save(user_id, data)

    return jsonify(recipe=new_recipe), 201


@app.route(
    "/api/recipes/<eid>",
    methods=["GET", "PATCH", "DELETE"]
)
@auth
def one_recipe(eid):
    user_id = g.user["id"]
    current_recipe = entry.get(user_id, eid)

    if not current_recipe:
        abort(404, "Recipe not found")

    # Delete the recipe.
    if request.method == "DELETE":
        entry.delete(user_id, eid)

        return "", 204

    # Update the recipe.
    if request.method == "PATCH":
        changes = body()

        merged_data = {
            **current_recipe,
            **changes
        }

        # Support updates using the older ingredients format.
        if (
            "ingredients" in changes
            and "ingredientItems" not in changes
        ):
            merged_data.pop("ingredientItems", None)

        validated_data = recipe_data(
            merged_data,
            user_id
        )

        current_recipe = entry.save(
            user_id,
            validated_data,
            eid
        )

    return jsonify(recipe=current_recipe)


# ========================================
# APPLICATION ENTRY POINT
# ========================================

if __name__ == "__main__":
    app.run(port=5000)