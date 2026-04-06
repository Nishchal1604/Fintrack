import enum


class UserRole(str, enum.Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class EntryType(str, enum.Enum):
    income = "income"
    expense = "expense"
