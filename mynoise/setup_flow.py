"""Interactive setup flow for the myNoise provider."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

import aiohttp
from music_assistant_models.config_entries import ConfigEntry
from music_assistant_models.enums import ConfigEntryType

from music_assistant.models.setup_flow import SetupFlowError

from .catalog import patron_login
from .constants import CONF_PATRON_EMAIL, CONF_PATRON_PASSWORD

if TYPE_CHECKING:
    from music_assistant.models.setup_flow import SetupSession

_ENTRIES = (
    ConfigEntry(key=CONF_PATRON_EMAIL, type=ConfigEntryType.STRING, required=True),
    ConfigEntry(key=CONF_PATRON_PASSWORD, type=ConfigEntryType.SECURE_STRING, required=False),
)


async def run_setup(session: SetupSession) -> None:
    """
    Collect the patron credentials, verify them with myNoise and create the instance.

    myNoise only grants access to its (donation-licensed) machines to donors, so
    the flow does not finish until myNoise has accepted the credentials. A myNoise
    account may optionally carry a password; when it does, myNoise rejects an
    email-only login and the password must be entered. A form never echoes a
    secret back, so a blank password field on a re-run keeps the password on file:
    correcting only the email does not demand the password again. A rejected login
    re-prompts (and the outcome stays locked in the provider until the refresh
    action retries it); a site that cannot be reached simply re-prompts so the
    user can retry.
    """
    errors: dict[str, str | SetupFlowError] | None = None
    setup_data = dict(session.context.setup_data)
    while True:
        entries = [
            replace(entry, value=setup_data.get(entry.key, entry.value)) for entry in _ENTRIES
        ]
        submitted = await session.form(entries, step_id="user", errors=errors, last_step=True)
        setup_data.update(submitted)
        email = str(setup_data.get(CONF_PATRON_EMAIL, "") or "").strip()
        password = str(setup_data.get(CONF_PATRON_PASSWORD, "") or "").strip()
        setup_data[CONF_PATRON_EMAIL] = email
        setup_data[CONF_PATRON_PASSWORD] = password
        stored = str(session.context.setup_data.get(CONF_PATRON_PASSWORD, "") or "").strip()
        try:
            accepted = await patron_login(session.mass, email, password)
            if not accepted and not password and stored:
                # the form cannot prefill the password: give credentials the user did
                # not (or could not) retype a second try with the password on file
                accepted = await patron_login(session.mass, email, stored)
                if accepted:
                    setup_data[CONF_PATRON_PASSWORD] = stored
        except aiohttp.ClientError, TimeoutError, OSError:
            errors = {
                "base": SetupFlowError(
                    "Could not reach myNoise to verify the patron credentials, try again"
                )
            }
            continue
        if not accepted:
            errors = {
                "base": SetupFlowError(
                    "myNoise did not accept these credentials: the email must match the "
                    "address of your myNoise donation, and an account that has a "
                    "password is only accepted with it"
                )
            }
            continue
        try:
            await session.finish(setup_data)
        except SetupFlowError as err:
            errors = {"base": err}
            continue
        return
