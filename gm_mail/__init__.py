"""Reusable client for GoodMorning Mail Sender."""

from gm_mail.client import AcceptedMail, GMMailClient, PermanentMailError, RetryableMailError

__all__ = ["AcceptedMail", "GMMailClient", "PermanentMailError", "RetryableMailError"]
