"""Business errors raised by services; main.py maps them to HTTP status codes.

ValueError (invalid input) is mapped to 400.
"""


class NoEncontrado(Exception):
    """The requested resource does not exist (404)."""


class Conflicto(Exception):
    """The action is not allowed in the resource's current state (409)."""


class NoAutenticado(Exception):
    """Missing, invalid or expired session (401)."""


class Prohibido(Exception):
    """The user is logged in but may not perform this action (403)."""


class ServicioNoDisponible(Exception):
    """An external service needed for the action is unreachable (503)."""
