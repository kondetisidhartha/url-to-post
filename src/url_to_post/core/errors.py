"""Errors the API turns into clear HTTP responses."""


class AppError(Exception):
    status_code = 500


class InvalidUrlError(AppError):
    """The URL is malformed or points somewhere we refuse to go."""

    status_code = 400


class FetchError(AppError):
    """The website could not be downloaded."""

    status_code = 502


class NoContentError(AppError):
    """The page was downloaded but has no readable article text."""

    status_code = 422


class InvalidFileError(AppError):
    """The uploaded file is not a PDF we can read."""

    status_code = 422


class LLMUnavailableError(AppError):
    """The LLM provider is unreachable or rejected our request."""

    status_code = 503


class ImageUnavailableError(AppError):
    """The image service is unreachable or rejected our request."""

    status_code = 503


class KeyMissingError(AppError):
    """The feature needs an API key that is not set."""

    status_code = 503


class GenerationError(AppError):
    """The LLM answered, but never with a usable result."""

    status_code = 502


class NotAllowedError(AppError):
    """The action is only available from this computer."""

    status_code = 403
