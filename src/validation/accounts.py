import re

from email_validator import validate_email, EmailNotValidError


def validate_email_correctness(raw_email: str) -> str:
    try:
        info = validate_email(raw_email, check_deliverability=False)
        return info.normalized
    except EmailNotValidError as e:
        raise ValueError(str(e)) from e


def validate_password_strength(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    elif not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter")
    elif not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter")
    elif not re.search(r"\d", password):
        raise ValueError("Password must contain at least one digit")
    elif not re.search(r"[@$!%*?&#]", password):
        raise ValueError("Password must contain at least one special character")
    return password
