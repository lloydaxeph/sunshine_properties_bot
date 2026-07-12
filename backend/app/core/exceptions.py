"""Custom exception hierarchy.

Every failure mode the app can hit maps to exactly one of these, each with a
status_code and a user-safe message that is returned to the client without
leaking internal details (stack traces stay server-side, in logs only).
"""


class AppError(Exception):
    """Base class for all application errors handled by the API layer."""

    status_code: int = 500
    user_message: str = "Something went wrong on our end. Please try again shortly."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.user_message
        super().__init__(self.detail)


class MissingAPIKeyError(AppError):
    status_code = 500
    user_message = "The assistant is temporarily unavailable due to a configuration issue."


class OpenAIRateLimitError(AppError):
    status_code = 503
    user_message = "We're getting a lot of requests right now. Please try again in a moment."


class OpenAIInvalidResponseError(AppError):
    status_code = 502
    user_message = "We had trouble generating a response. Please try again."


class NetworkError(AppError):
    status_code = 503
    user_message = "We're having trouble connecting to our services. Please try again shortly."


class EmptyKnowledgeBaseError(AppError):
    status_code = 200
    user_message = (
        "I couldn't find that information in our records yet. "
        "Our knowledge base may still be getting set up -- please reach out to "
        "sales@sunshineproperties.ph and our team will help you directly."
    )


class InvalidDocumentError(AppError):
    """Raised only during offline indexing when a source markdown file is malformed."""

    status_code = 422
    user_message = "One of the knowledge base documents could not be processed."


class TokenLimitExceededError(AppError):
    status_code = 413
    user_message = "Your message is too long. Please shorten it and try again."


class ConversationNotFoundError(AppError):
    status_code = 404
    user_message = "We couldn't find that conversation."
