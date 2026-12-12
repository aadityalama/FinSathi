from rest_framework.pagination import LimitOffsetPagination


class StandardLimitOffsetPagination(LimitOffsetPagination):
    """Project-wide pagination: ?limit=20&offset=0.

    Every list endpoint (transactions, budgets, reports, ...) will use this
    automatically because it is configured as DEFAULT_PAGINATION_CLASS.
    """

    default_limit = 20
    max_limit = 100  # protects the database from huge ?limit= values
