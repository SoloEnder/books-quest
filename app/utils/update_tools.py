import logging

import requests
from PySide6 import QtWidgets

from app.src.services import langs

logger = logging.getLogger(__name__)


def show_error(title: str | None = None, *, msg: str):
    QtWidgets.QMessageBox.critical(None, title or "Check for Updates", msg)


def get_latest_release_infos(url: str, langs: langs.LangsService) -> None | dict:
    logger.info(f"Getting latest release infos from {url}...")

    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()

    except requests.Timeout:
        logger.error("Could not get app latest release infos : request timed out")
        show_error(
            msg=langs.tr("updates.errors.latest_release_infos.request_timed_out")
        )
        return

    except requests.HTTPError as httperr:
        logger.error(f"Could not get app latest release infos : {httperr}")
        show_error(
            msg=langs.tr("updates.errors.latest_release_infos.httperr", httperr=httperr)
        )
        return

    except Exception:
        logger.exception("Unable to get latest release infos : ")
        show_error(msg=langs.tr("updates.errors.unable_to_check_for_updates"))
        return

    return response.json()


def download_pop_up(release_infos: dict, title, msg, download_button_text: str):
    pop_up = QtWidgets.QMessageBox(
        QtWidgets.QMessageBox.Icon.Information,
        title,
        msg,
        QtWidgets.QMessageBox.StandardButton.Cancel,
    )
    download_button = pop_up.addButton(
        download_button_text, QtWidgets.QMessageBox.ButtonRole.YesRole
    )
    pop_up.exec()
    return pop_up.clickedButton() == download_button
