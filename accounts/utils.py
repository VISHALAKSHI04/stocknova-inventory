def get_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return "Admin"
    profile = getattr(user, "profile", None)
    return profile.role if profile else "Staff"
