class StoreError(Exception):
    """Base class for expected store management domain errors."""


class InvalidOrderError(StoreError):
    pass


class UnknownMenuItemError(StoreError):
    pass


class NotFoundError(StoreError):
    pass


class InvalidTaskTransitionError(StoreError):
    pass


class InvalidCounterAssignmentError(StoreError):
    pass
