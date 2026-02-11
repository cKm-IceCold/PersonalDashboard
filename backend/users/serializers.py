"""
Serializers for User Authentication

Serializers are the "translation layer" between JSON (from frontend) and Python objects (in Django).
They handle:
1. Validation - Ensuring data meets business rules (e.g., email format, password strength)
2. Transformation - Converting data to/from the database model
3. Nesting - Handling related objects (e.g., returning user data with tokens)

Why different serializers?
- RegisterSerializer: Needs password confirmation field (not on model)
- LoginSerializer: Custom logic to generate tokens (doesn't inherit from ModelSerializer)
- UserSerializer: Simple read-only representation of user data
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

# Get the CustomUser model we defined in models.py
# Using get_user_model() is best practice - it allows easy swapping of user models
User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """
    Simple serializer for displaying user information.
    
    Used by:
    - /auth/me endpoint (to return current user)
    - /auth/register response (to return created user)
    - /auth/login response (to return authenticated user)
    
    What it does:
    - Takes a User object from database
    - Converts it to JSON with only the fields we specify
    - read_only_fields ensures these can't be modified through this serializer
    
    Example output:
    {
        "id": 1,
        "email": "user@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "created_at": "2026-02-11T10:30:00Z"
    }
    """
    
    class Meta:
        model = User
        # Only include these fields in the JSON response
        # We exclude password (never expose it, even hashed)
        fields = ['id', 'email', 'first_name', 'last_name', 'created_at']
        read_only_fields = ['id', 'created_at']  # These come from DB, can't be changed by user


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration (POST /auth/register).
    
    Key difference from UserSerializer:
    - Includes password and password_confirmation fields
    - password_confirmation is NOT a database field - it's just for validation
    - Performs custom validation: check password strength, confirm passwords match
    
    Why custom validation?
    - We want to reject weak passwords BEFORE saving to database
    - We want to confirm user typed password correctly
    
    Example input from frontend:
    {
        "email": "newuser@example.com",
        "password": "SecurePass123!",
        "password_confirmation": "SecurePass123!"
    }
    
    Example output (success):
    {
        "id": 1,
        "email": "newuser@example.com"
    }
    
    Example error (password too short):
    {
        "password": ["This field must be at least 8 characters."]
    }
    """
    
    # This field is NOT on the User model - it's only for validation
    # write_only=True means: accept it in input, but don't include it in output
    password_confirmation = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    # The password field from the model, but we customize it
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,  # Minimum 8 characters
        style={'input_type': 'password'},
        help_text="Password must be at least 8 characters."
    )
    
    class Meta:
        model = User
        # Fields that can be set during registration
        fields = ['email', 'password', 'password_confirmation', 'first_name', 'last_name']
        extra_kwargs = {
            'first_name': {'required': False},  # Optional field
            'last_name': {'required': False},   # Optional field
        }
    
    def validate(self, data):
        """
        Custom validation - called after all field-level validation passes.
        
        This is where we check:
        1. Password and password_confirmation match
        2. Email is not already registered
        
        Why separate from field validation?
        - Field validation checks ONE field (e.g., password length)
        - Custom validation checks RELATIONSHIPS between fields (password match)
        
        Args:
            data (dict): Dictionary of validated field values
            
        Returns:
            dict: The validated data (or raises ValidationError)
            
        Raises:
            serializers.ValidationError: If validation fails
        """
        
        password = data.get('password')
        password_confirmation = data.get('password_confirmation')
        
        # Check 1: Passwords must match
        if password != password_confirmation:
            raise serializers.ValidationError({
                'password_confirmation': 'Passwords do not match.'
            })
        
        # Check 2: Email must not already exist
        # .exists() returns True if ANY user with this email exists
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError({
                'email': 'User with this email already exists.'
            })
        
        # Don't return password_confirmation - it's not needed further
        data.pop('password_confirmation')
        
        return data
    
    def create(self, validated_data):
        """
        Create a new user after validation passes.
        
        Why override create()?
        - By default, ModelSerializer.create() would call User(**validated_data)
        - But User model's create_user() method does password hashing
        - We must call create_user(), not User()
        
        What create_user() does (from models.py):
        1. Normalizes email (lowercases domain part)
        2. Hashes password via set_password()
        3. Saves to database
        
        Args:
            validated_data (dict): Cleaned data with password and email
            
        Returns:
            User: The newly created user object
        """
        
        # Use our CustomUserManager's create_user method
        # This ensures password is hashed, not stored as plain text
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        
        return user


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login (POST /auth/login).
    
    Key differences from RegisterSerializer:
    - Does NOT inherit from ModelSerializer (uses base Serializer)
    - Does NOT create user - just authenticates
    - Returns JWT tokens along with user data
    - Uses Django's check_password() to verify password
    
    Why not ModelSerializer?
    - We're not creating/updating a User object
    - We're doing custom authentication logic
    - We're returning tokens (not a database field)
    
    Example input:
    {
        "email": "user@example.com",
        "password": "SecurePass123!"
    }
    
    Example output (success):
    {
        "user": {
            "id": 1,
            "email": "user@example.com",
            "first_name": "John"
        },
        "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
        "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
    
    Example error (wrong password):
    {
        "detail": "Invalid email or password."
    }
    """
    
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    
    def validate(self, data):
        """
        Authenticate user by email and password.
        
        This happens AFTER field validation:
        - email must be valid email format (checked automatically)
        - password must be provided (checked automatically)
        
        But we need to check:
        - User exists with this email
        - Password is correct
        
        Why not validate_email() or validate_password()?
        - Those check individual fields
        - We need to check the COMBINATION: does this email + password exist?
        
        Args:
            data (dict): Contains 'email' and 'password' from request
            
        Returns:
            dict: Contains user object and tokens if valid
            
        Raises:
            serializers.ValidationError: If email not found or password wrong
        """
        
        email = data.get('email')
        password = data.get('password')
        
        # Try to find user by email
        # We use email as unique identifier (not username)
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # User not found - don't reveal this for security
            # ("invalid email or password" is better than "user not found")
            raise serializers.ValidationError({
                'detail': 'Invalid email or password.'
            })
        
        # User exists - now check password
        # check_password() returns True if password matches the hash
        if not user.check_password(password):
            # Password is wrong
            raise serializers.ValidationError({
                'detail': 'Invalid email or password.'
            })
        
        # Both email and password are correct
        # Generate JWT tokens for this user
        refresh = RefreshToken.for_user(user)
        
        # Store tokens in validated_data so view can access them
        data['user'] = user
        data['refresh_token'] = str(refresh)
        data['access_token'] = str(refresh.access_token)
        
        return data


class LoginResponseSerializer(serializers.Serializer):
    """
    Serializer for login endpoint response.
    
    Why a separate response serializer?
    - LoginSerializer validates request data
    - LoginResponseSerializer formats the response
    - Keeps concerns separate (request validation vs response format)
    
    This serializer has no validation - it just structures the response.
    """
    
    user = UserSerializer()
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
