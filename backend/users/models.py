from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

# 1. THE MANAGER (Handles user creation logic)
# A custom manager is required when you change the USERNAME_FIELD from 'username' to 'email'.
class CustomUserManager(BaseUserManager):
    """
    Custom manager for CustomUser where email is the unique identifier
    for authentication instead of usernames.
    """
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular User with the given email and password.
        """
        if not email:
            raise ValueError('The Email field must be set')
        
        # Normalize the email address by lowercasing the domain part of it.
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        
        # This method handles password hashing set_password() 
        # so the password isn't stored in plain text.
        user.set_password(password)
        
        # Save the user instance to the database.
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a SuperUser with the given email and password.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)

# 2. THE MODEL
# Inheriting from AbstractUser gives us all the standard fields (first_name, last_name, etc.)
# but allows us to override the username behavior.
class CustomUser(AbstractUser):
    """
    Custom User model where email is the primary identifier.
    """
    username = None  # We explicitly remove the username field.
    email = models.EmailField(unique=True) # Email is now unique and required.
    created_at = models.DateTimeField(auto_now_add=True)

    # Tell Django to use our custom manager defined above.
    objects = CustomUserManager()

    # Set email as the field used for logging in.
    USERNAME_FIELD = 'email'
    
    # List of fields required when creating a user via createsuperuser (email/password are implicit).
    REQUIRED_FIELDS = []

    def __str__(self):
        """String representation of the user (returns their email)."""
        return self.email
