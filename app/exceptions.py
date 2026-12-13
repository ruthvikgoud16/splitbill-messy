class BadInput(ValueError):
    """The request is well formed but breaks a rule in the spec. Answered with 400."""


class NotFound(LookupError):
    """The group does not exist. Answered with 404."""
