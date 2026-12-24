from __future__ import annotations

import hashlib
import logging
import webbrowser

from PySide6 import QtCore, QtGui, QtWidgets

from app.src import api
from app.ui.main_pages import base_page
from app.utils import images_tools, utils_funcs


class SettingsPage(base_page.BasePage):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
    ):
        super().__init__(parent, api)
        self.logger = logging.getLogger()
        self.PAGE_NAME = "SETTINGS_PAGE"
        self.nav_bar = MainNavigationBar(None)
        self.main_lyt.addWidget(self.nav_bar)
        self.setObjectName("SettingsPage")
        utils_funcs.load_and_set_ss(
            self.res_files.get_res("assets.qss.settings_page"),
            widget=self,
            logger=self.logger,
        )

        # ---- The dictionnary which contains the page object ----
        self._sections = {}

        # ---- The widgets which display the differents settings sections ----
        self._sections_displayer = QtWidgets.QStackedWidget()

        # ---- Creating and adding the differents settings sections ----
        self.nav_bar.section_requested_sg.connect(
            self.set_displayed_section
        )  # The naviguation bar
        self.appearance_settings = AppearanceSettings(
            None,
            self.api,
            images_tools.get_svg_icon(
                self.res_files.get_res("assets.icons.color_palette")
            ),
        )
        self.reading_settings = ReadingSettings(
            None,
            self.api,
            images_tools.get_svg_icon(self.res_files.get_res("assets.icons.read")),
        )
        self.update_settings = UpdateSettings(
            None,
            self.api,
            images_tools.get_svg_icon(self.res_files.get_res("assets.icons.refresh")),
        )
        self.about_settings = HelpSettings(
            None,
            self.api,
            images_tools.get_svg_icon(
                self.res_files.get_res("assets.icons.question_circle")
            ),
        )

        # -- A pop up to ask user what to do when exiting the page without applying the changes
        self.exit_confirm_window = QtWidgets.QMessageBox(
            QtWidgets.QMessageBox.Icon.Warning,
            self.langs.tr("settings.settings"),
            self.langs.tr("shared.msg.unsaved_changes_warn"),
            parent=self,
        )
        self.exit_confirm_window.setObjectName("ExitWithoutSavingWindow")
        self.apply_changes_btn = self.exit_confirm_window.addButton(
            self.langs.tr("shared.actions.apply_changes"),
            QtWidgets.QMessageBox.ButtonRole.ApplyRole,
        )
        self.apply_changes_btn.setObjectName("ApplyChangesButton")
        self.abort_changes_btn = self.exit_confirm_window.addButton(
            self.langs.tr("shared.actions.discard_changes"),
            QtWidgets.QMessageBox.ButtonRole.DestructiveRole,
        )
        self.abort_changes_btn.setObjectName("AbortChangesButton")
        self.cancel_exit_btn = self.exit_confirm_window.addButton(
            self.langs.tr("shared.actions.cancel"),
            QtWidgets.QMessageBox.ButtonRole.RejectRole,
        )
        self.cancel_exit_btn.setObjectName("CancelButton")

        self.apply_button = QtWidgets.QPushButton(
            self.langs.tr("shared.actions.apply_changes")
        )
        self.apply_button.setIcon(
            images_tools.get_svg_icon(
                self.res_files.get_res("assets.icons.save"), color="green"
            )
        )
        self.apply_button.clicked.connect(self.apply_and_refresh)
        self.add_section(
            self.appearance_settings,
            self.langs.tr("settings.general.appearance.section_title"),
        )
        self.add_section(
            self.reading_settings,
            self.langs.tr("settings.general.readings.section_title"),
        )
        self.add_section(
            self.update_settings,
            self.langs.tr("settings.general.update.section_title"),
        )
        self.add_section(
            self.about_settings,
            self.langs.tr("settings.general.help.section_title"),
        )

        self.main_lyt.addWidget(self.nav_bar, 0, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        self.main_lyt.addWidget(
            self._sections_displayer, 0, 1, 2, 1, QtCore.Qt.AlignmentFlag.AlignTop
        )
        self.main_lyt.addWidget(self.apply_button, 1, 0)

    def apply_and_refresh(self):
        """
        Send a signal to all SettingsSection to save the settings, and emit the signal to refresh UI
        """
        self.logger.info("Applying new settings...")
        self.qt_signals.emit_signal(
            "edit_progress_msg", self.langs.tr("settings.msg.applying_changes")
        )
        self.settings.save_user_settings(self.res_files.get_res("data.user.settings"))
        self.qt_signals.emit_signal("refresh_ui_sg")
        self.qt_signals.emit_signal("edit_progress_msg", "")
        QtWidgets.QMessageBox.information(
            None, "Settings", self.langs.tr("settings.msg.settings_updated")
        )

    def on_closing(self) -> bool:
        """
        Check if the changes have been applied.
        If they aren't saved, a pop up asking user what to do will be shown
        """
        settings_applied = self.settings_applied()

        if settings_applied:
            return True

        self.exit_confirm_window.exec()
        if self.exit_confirm_window.clickedButton() == self.apply_changes_btn:
            self.apply_and_refresh()

        elif self.exit_confirm_window.clickedButton() == self.abort_changes_btn:
            self.settings.load_user_settings()
            self.settings.apply_user_settings()
            return True

        elif self.exit_confirm_window.clickedButton() == self.cancel_exit_btn:
            return False

        return True

    def settings_applied(self) -> bool:
        """
        Save changes to a temporary file, and check if this file hash is the same as the real user settings file.
        If the hash aren't the same, then the changes applied to the settings are considered unsaved

        Returns
        -------
        - bool: whether the settings changes are considered applied or not.
        """
        # -- Save user settings in a temporary file --
        self.settings.save_user_settings(self.res_files.get_res("tmp.user_settings"))
        real_settings_hash = self.get_settings_file_hash(
            self.res_files.get_res("data.user.settings")
        )
        tmp_settings_hash = self.get_settings_file_hash(
            self.res_files.get_res("tmp.user_settings")
        )
        return real_settings_hash == tmp_settings_hash

    def get_settings_file_hash(self, filepath: str):
        """
        Intended to get the sha256 of a settings file. Can be used on any file.

        Parameters
        ----------
        - filepath (str): the path to the file
        """
        with open(filepath, "rb") as f:
            settings_hash = hashlib.file_digest(f, "sha256")
        return settings_hash.hexdigest()

    def has_section(self, section: SettingsSection) -> bool:
        """
        Check if `section` is integrated to this SettingsHandler.
        Return True if this is the case, otherwise False.

        Parameters
        ----------
        section (SettingsSection): the section to check

        Returns
        -------
        bool: if the section is integrated or not

        Details
        -------
        This method first check if the section.SECTION_NAME attribute is a key of the `_sections` dict attribute,
        then check if the `section` value in the dict is the same object as the `section` parameter.
        """
        if section.SECTION_NAME in self._sections.keys():
            if self._sections[section.SECTION_NAME] == section:
                return False

            else:
                return True
        else:
            return False

    def has_section_with_name(self, section_name: str) -> bool:
        """
        This method checks if `section_name` is a key of `_sections` attribute
        Return True if yes, otherwise False
        """
        if section_name in self._sections.keys():
            return True
        else:
            return False

    def add_section(self, section: SettingsSection, nav_button_text: str):
        """
        Integrate a new `SettingsSection` instance to this `SettingsHandler`

        Parameters
        ----------
        section: an instance of `SettingsSection`
        nav_button_text: The button displayed on the naviguation button for this section
        """
        if not self.has_section(section):
            self._sections[section.SECTION_NAME] = section
            self._sections_displayer.addWidget(section)
            self.nav_bar.add_section_button(
                section.SECTION_NAME, nav_button_text, section.icon
            )

        else:
            raise ValueError(
                f"A SettingsSection named '{section.SECTION_NAME} is already integrated !'"
            )

    def remove_section(self, section: SettingsSection):
        """
        Integrate a new `SettingsSection` instance to this `SettingsHandler`
        """
        if self.has_section(section):
            del self._sections[section.SECTION_NAME]
            self.nav_bar.remove_section_button(section.SECTION_NAME)

        else:
            raise ValueError(
                f"Section with name '{section.SECTION_NAME}' not integrated to this SettingsPage!'"
            )

    def set_displayed_section(self, section_name: str):
        """
        Set the currently displayed settings section to the one at `section_name`

        Raises
        ------
        ValueError: if no settings sectioon with this name is found
        """
        if self.has_section_with_name(section_name):
            self._sections_displayer.setCurrentWidget(self._sections[section_name])

        else:
            raise ValueError(f"Unknown section name : '{section_name}'")


class SettingsSection(QtWidgets.QWidget):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        section_name: str,
        header_lang_path: str,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(parent)
        self.SECTION_NAME = section_name
        self.header_lang_path = header_lang_path
        self.api = api
        self.books = self.api.books
        self.res_files = self.api.res_files
        self.settings = self.api.settings
        self.langs = self.api.langs
        self.qt_signals = self.api.qt_signals
        self.icon = icon

        self.base_lyt = QtWidgets.QGridLayout()
        self.setLayout(self.base_lyt)

        self._child_sections: dict[str, SettingsSection] = {}

        self.header_lb = QtWidgets.QLabel(self.langs.tr(header_lang_path))
        self.header_lb.setProperty("role", "h2")
        self.base_lyt.addWidget(self.header_lb, 0, 0, QtCore.Qt.AlignmentFlag.AlignLeft)

    def has_child_section(self, section: SettingsSection) -> bool:
        """
        Check if `section` is a child of this SettingsSection.
        Return True if this is the case, otherwise False.

        Parameters
        ----------
        section (SettingsSection): the section to check

        Returns
        -------
        bool: if  `section` is a child or not

        Details
        -------
        This method first check if the section.SECTION_NAME attribute is a key of the `_child_sections` dict attribute,
        then check if the `section` value in the dict is the same object as the `section` parameter.
        """
        if section.SECTION_NAME in self._child_sections.keys():
            if self._child_sections[section.SECTION_NAME] == section:
                return True

            else:
                return False

        else:
            return False

    def set_header_text(self, text: str):
        self.header_lb.setText(text)

    def add_child_section(self, section: SettingsSection):
        """
        Add `section` as a child section of this SettingsSection
        """
        self._child_sections[section.SECTION_NAME] = section
        self.base_lyt.addWidget(section)


class GeneralSettings(SettingsSection):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "General",
            "settings.general.section_title",
            api,
            icon,
        )


class AppearanceSettings(SettingsSection):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "APPEARANCE",
            "settings.general.appearance.section_title",
            api,
            icon,
        )
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.appearance.section_description")
        )
        self.header_lb.setProperty("role", "h3")
        self.langs_settings = LangsSettings(
            None,
            self.api,
        )
        self.theme_settings = ThemeSettings(
            None,
            self.api,
        )
        self.add_child_section(self.theme_settings)
        self.add_child_section(self.langs_settings)


class ThemeSettings(SettingsSection):
    """
    The SettingsSection for the languages options
    """

    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "THEME_SETTINGS",
            "settings.general.appearance.theme.section_title",
            api,
            icon,
        )
        self.header_lb.setProperty("role", "h4")
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.appearance.theme.section_description")
        )
        self.edit_theme_lb = QtWidgets.QLabel(
            self.langs.tr("settings.general.appearance.theme.interface_theme")
        )
        self.theme_selection_combob = QtWidgets.QComboBox()
        self.theme_selection_combob.setFixedSize(200, 25)
        self.theme_selection_combob.setObjectName("ThemeSelectionCombobox")
        self.theme_opt_indexes = {
            "light": 0,
            "system": 1,
            "dark": 2,
        }
        self.theme_selection_combob.addItem(
            self.langs.tr("settings.general.appearance.theme.light_theme"),
            "light",
        )
        self.theme_selection_combob.addItem(
            self.langs.tr("settings.general.appearance.theme.follow_system_theme"),
            "system",
        )
        self.theme_selection_combob.addItem(
            self.langs.tr("settings.general.appearance.theme.dark_theme"),
            "dark",
        )
        self.theme_selection_combob.setCurrentIndex(
            self.theme_opt_indexes[
                str(self.settings.get_setting_value("general.appearance.theme"))
            ]
        )
        self.theme_selection_combob.currentIndexChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.appearance.theme",
                self.theme_selection_combob.currentData(),
            )
        )
        self.base_lyt.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.base_lyt.addWidget(self.edit_theme_lb)
        self.base_lyt.addWidget(self.theme_selection_combob, 1, 1)


class LangsSettings(SettingsSection):
    """
    The SettingsSection for the languages options
    """

    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "LANGS_SETTINGS",
            "settings.general.appearance.language.section_title",
            api,
            icon,
        )
        self.header_lb.setProperty("role", "h4")
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.appearance.language.section_description")
        )

        # --- The widgets for the language selection
        self.lang_selection_lb = QtWidgets.QLabel(
            self.langs.tr("settings.general.appearance.language.edit_current_lang")
        )
        self.lang_selection_combob = QtWidgets.QComboBox()
        self.lang_selection_combob.setFixedSize(200, 25)
        self.languages_opts_indexes = {
            "fr": 0,
            "en": 1,
        }
        self.lang_selection_combob.addItem("Français", "fr")
        self.lang_selection_combob.addItem("English", "en")
        self.lang_selection_combob.setCurrentIndex(
            self.languages_opts_indexes[
                str(self.settings.get_setting_value("general.appearance.language"))
            ]
        )
        self.lang_selection_combob.currentIndexChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.appearance.language",
                self.lang_selection_combob.currentData(),
            )
        )
        self.base_lyt.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.base_lyt.addWidget(
            self.lang_selection_lb,
            1,
            0,  # QtGui.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(
            self.lang_selection_combob,
            1,
            1,  # QtGui.Qt.AlignmentFlag.AlignLeft
        )


class ReadingSettings(SettingsSection):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "READING_SETTINGS",
            "settings.general.readings.section_title",
            api,
            icon,
        )
        self.header_lb.setProperty("role", "h3")
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.readings.section_description")
        )
        self.show_session_summary_after_reading_check_b = QtWidgets.QCheckBox(
            self.langs.tr(
                "settings.general.readings.show_session_summary_after_reading"
            ),
        )
        self.show_session_summary_after_reading_check_b.setChecked(
            self.settings.get_setting_value(
                "general.readings.show_session_summary_after_reading"
            )
        )
        self.show_session_summary_after_reading_check_b.checkStateChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.readings.show_session_summary_after_reading",
                self.show_session_summary_after_reading_check_b.isChecked(),
            )
        )
        self.show_congratulations_message_when_finishing_book_check_b = QtWidgets.QCheckBox(
            self.langs.tr(
                "settings.general.readings.show_congratulation_message_when_finishing_book"
            )
        )
        self.show_congratulations_message_when_finishing_book_check_b.setChecked(
            self.settings.get_setting_value(
                "general.readings.show_congratulation_message_when_finishing_book"
            )
        )
        self.show_congratulations_message_when_finishing_book_check_b.checkStateChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.readings.show_congratulation_message_when_finishing_book",
                self.show_congratulations_message_when_finishing_book_check_b.isChecked(),
            )
        )
        self.base_lyt.addWidget(self.show_session_summary_after_reading_check_b)
        self.base_lyt.addWidget(
            self.show_congratulations_message_when_finishing_book_check_b
        )


class UpdateSettings(SettingsSection):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "update_settings",
            "settings.general.update.section_title",
            api,
            icon,
        )
        self.header_lb.setProperty("role", "h3")
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.update.section_description")
        )

        # Label that display app current version
        self.current_version_lb = QtWidgets.QLabel()
        self.current_version_lb.setObjectName("AppVersionLabel")
        self.qt_signals.emit_signal(
            "write_version_on_widget_sg", self.current_version_lb
        )
        self.current_version_lb.setText(
            f"Books Quest v{self.current_version_lb.text()}"
        )
        self.check_update_b = QtWidgets.QPushButton(
            self.langs.tr("settings.general.update.actions.check_update")
        )
        self.check_update_b.clicked.connect(
            lambda: self.qt_signals.emit_signal("check_for_updates_sg", True)
        )
        self.auto_check_for_update_cb = QtWidgets.QCheckBox(
            self.langs.tr("settings.general.update.actions.enable_auto_update_check")
        )
        self.auto_check_for_update_cb.setChecked(
            self.settings.get_setting_value("general.update.auto_update_check_enabled")
        )
        self.auto_check_for_update_cb.checkStateChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.update.auto_update_check_enabled",
                self.auto_check_for_update_cb.isChecked(),
            )
        )
        self.check_update_b.setObjectName("CheckUpdateButton")
        self.check_update_b.setSizePolicy(QtWidgets.QSizePolicy())
        self.updates_channel_data = {
            "stable": 0,
            "alpha": 1,
            "nightly": 1,
        }  # "nightly" is here for compatibility purpose
        self.updates_channel_selector_lb = QtWidgets.QLabel(
            self.langs.tr(
                "settings.general.update.actions.updates_channel.selector_label"
            )
        )
        self.updates_channel_selector_lb.setToolTip(
            self.langs.tr(
                "settings.general.update.actions.updates_channel.selector_label_tooltip"
            )
        )
        self.updates_channel_selector_lb.setObjectName("UpdatesChannelSelectorLabel")
        self.updates_channel_selector = QtWidgets.QComboBox()
        self.updates_channel_selector.setObjectName("UpdatesChannelSelector")
        self.updates_channel_selector.setMaximumWidth(200)
        self.updates_channel_selector.addItem(
            self.langs.tr(
                "settings.general.update.actions.updates_channel.selector_choices.stable"
            ),
            "stable",
        )
        self.updates_channel_selector.addItem(
            self.langs.tr(
                "settings.general.update.actions.updates_channel.selector_choices.alpha"
            ),
            "alpha",
        )
        self.updates_channel_selector.setToolTip(
            self.langs.tr(
                "settings.general.update.actions.updates_channel.selector_tooltip"
            )
        )
        self.updates_channel_selector.setCurrentIndex(
            self.updates_channel_data[
                self.settings.get_setting_value("general.update.updates_channel")
            ]
        )
        self.updates_channel_selector.currentIndexChanged.connect(
            lambda: self.settings.set_setting_value(
                "general.update.updates_channel",
                self.updates_channel_selector.currentData(),
            )
        )
        self.base_lyt.addWidget(
            self.current_version_lb, 1, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(
            self.updates_channel_selector_lb, 2, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(self.updates_channel_selector, 2, 1)
        self.base_lyt.addWidget(
            self.auto_check_for_update_cb, 3, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(
            self.check_update_b, 4, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )


class HelpSettings(SettingsSection):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        api: api.API,
        icon: QtGui.QIcon | None = None,
    ):
        super().__init__(
            parent,
            "help_settings",
            "settings.general.help.section_title",
            api,
            icon,
        )
        self.header_lb.setProperty("role", "h3")
        self.header_lb.setStatusTip(
            self.langs.tr("settings.general.help.section_description")
        )
        self.report_issues_pb = QtWidgets.QPushButton(
            self.langs.tr("settings.general.help.actions.report_issues")
        )
        self.report_issues_pb.clicked.connect(
            lambda: webbrowser.open_new_tab(
                "https://github.com/SoloEnder/books-quest/issues"
            )
        )
        self.about_bq_pb = QtWidgets.QPushButton(
            self.langs.tr("settings.general.help.actions.about_books_quest")
        )
        self.about_bq_pb.clicked.connect(
            lambda: self.qt_signals.emit_signal("show_about_sg", True)
        )

        self.about_qt_pb = QtWidgets.QPushButton("About Qt")
        self.about_qt_pb.clicked.connect(QtWidgets.QApplication.aboutQt)

        self.base_lyt.addWidget(
            self.report_issues_pb, 1, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(
            self.about_bq_pb, 2, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )
        self.base_lyt.addWidget(
            self.about_qt_pb, 3, 0, QtCore.Qt.AlignmentFlag.AlignLeft
        )


class MainNavigationBar(QtWidgets.QWidget):
    # --- Signal is emitted when the click on ones of the section's button in the naviguation bar ---
    section_requested_sg = QtCore.Signal(str)

    def __init__(self, parent: QtWidgets.QWidget | None):
        super().__init__(parent)
        self.lyt = QtWidgets.QVBoxLayout()
        self._sections_buttons: dict[str, QtWidgets.QPushButton] = {}
        self.setLayout(self.lyt)

    def has_button_for_section(self, section_name: str) -> bool:
        """
        Checks if there is a button for `section_name`, return True if yes, otherwise return False
        """

        if section_name in self._sections_buttons.keys():
            return True

        else:
            return False

    def add_section_button(
        self, section_name: str, displayed_text: str, icon: QtGui.QIcon | None = None
    ):
        """
        Add a new button for naviguate to a settings section with `section_name`

        Parameters
        ----------
        section_name: the name of the section to naviguate
        displayed_text: the text displayed on the button

        Raises
        ------
        ValueError: if `section_name` is already assigned to a button
        """

        if section_name not in self._sections_buttons.keys():
            button = QtWidgets.QPushButton(displayed_text)
            if icon:
                button.setIcon(icon)
            button.setProperty("role", "NaviguationButton")
            button.clicked.connect(lambda: self.section_requested_sg.emit(section_name))
            self._sections_buttons[section_name] = button
            self.lyt.addWidget(button)

        else:
            raise ValueError(f"A section button for {section_name} already exists")

    def remove_section_button(self, section_name: str):
        """
        Removes the naviguation button for `section_name`

        Raises
        ------
        ValueError: if `section_name` is not assigned to a button
        """

        if section_name in self._sections_buttons.keys():
            self.lyt.removeWidget(self._sections_buttons[section_name])
            del self._sections_buttons[section_name]

        else:
            raise ValueError(f"Unknown section name {section_name}")
