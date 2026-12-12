from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Manager for a User model that logs in with an email address.

    Django calls ``create_user`` for normal accounts and ``create_superuser``
    for ``createsuperuser``. Both funnel into ``_create_user`` so password
    hashing and email normalisation happen in exactly one place.
    """

    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email):
        """Store every email in lower case.

        Django's default only lower-cases the domain part. For a login
        identifier, lower-casing the whole address avoids confusing duplicate
        accounts such as "Raj@example.com" and "raj@example.com".
        """
        email = super().normalize_email(email)
        return email.strip().lower() if email else email

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")

        # Lower-cases the domain part and strips whitespace.
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)  # hashes the password, never stores it raw
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("A superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("A superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """FinSathi user account, identified by email instead of username.

    AbstractUser already provides password storage, is_active, is_staff,
    is_superuser, groups, permissions and date fields. We remove ``username``
    and make ``email`` the unique login identifier.
    """

    username = None
    email = models.EmailField("email address", unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # createsuperuser asks for email and password only

    objects = UserManager()

    def __str__(self):
        return self.email
