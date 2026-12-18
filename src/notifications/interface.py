from abc import ABC, abstractmethod


class EmailSenderInterface(ABC):
    """Abstract interface for sending transactional emails."""

    @abstractmethod
    async def send_activation_email_request(
        self, to_email: str, activation_link: str
    ) -> None:
        """Send an account activation email containing a verification link.

        Args:
            to_email: The recipient's email address.
            activation_link: The URL used to activate the user's account.
        """
        pass

    @abstractmethod
    async def send_activation_email_completed(
        self, to_email: str, login_link: str
    ) -> None:
        """Send a confirmation email after the account has been activated.

        Args:
            to_email: The recipient's email address.
            login_link: The URL where the user can sign in.
        """
        pass

    @abstractmethod
    async def send_password_reset_request(self, to_email: str, reset_link: str) -> None:
        """Send a password reset email containing a reset link.

        Args:
            to_email: The recipient's email address.
            reset_link: The URL used to reset the user's password.
        """
        pass

    @abstractmethod
    async def send_password_reset_completed(
        self, to_email: str, login_link: str
    ) -> None:
        """Send a confirmation email after the password has been successfully changed.

        Args:
            to_email: The recipient's email address.
            login_link: The URL where the user can sign in with the new password.
        """
        pass
