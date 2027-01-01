"""
This module contains the code for the PaginationView system

Classes
-------
- PaginationView: the pagination view handler
- PagesViewer: a widget used by PaginationView to display the widgets
- PagesBrowser: a widget used by the PageinationView to display the pages selector
"""

from logging import getLogger

from PySide6 import QtWidgets


class PaginationView(QtWidgets.QWidget):
    """
    Display widgets in pages\n
    Each pages can display a specific number of widgets\n
    To navigate between the page, a layout containing a button with the page number for every pages is displayed at the bottom\n
    The pages (and the widgets on them) are created the first time they are displayed (e.g. the first time the user go on them)\n

    Attributes
    ---------
    - widget_creator(func):
        a function that will be called every time a new widget must be created, the index attribuated to the widget is passed as first argument
    - max_widgets_count(int):
        the total numbers of widgets that this widget can show. used in combination to `widgets_per_page` to get the number of pages.
    - widgets_per_page(int):
        the maximum amount of widget each page should display, changing the value of this property will
        refresh the currently displayed page
    - currently_displayed_widgets(dict[int, QWidget]):
        the widgets currently displayed, the keys are their indexes
    - pages_viewer(PagesViewer):
        the widget that displays the pages and ther widgets
    - pages_browser(PagesBrowser):
        a widget that show an horizontal list of buttons to navigate between the pages
    - lyt(QVBoxLayout):
        the layout of this widget, where all the child widgets are displayed
    - logger(logging.Logger):
        the logger
    """

    def __init__(
        self, widget_creator, max_widgets_count: int, widgets_per_page: int = 10
    ):
        """
        Parameters
        ----------
        - widget_creator(func): a function that will be called every time a new widget must be created, the index attribuated to the widget is passed as first argument
        - max_widgets_count(int): the total numbers of widgets that this widget can show. used in combination to `widgets_per_page` to get the number of pages.
        - widgets_per_page(int): the maximum amount of widget each page should display
        """
        super().__init__()
        self.widgets_creator = widget_creator
        self.max_widgets_count = max_widgets_count
        self._widgets_per_page = widgets_per_page
        self._widgets: dict[int, QtWidgets.QWidget | None] = {
            position: None for position in range(self.max_widgets_count)
        }

        self.logger = getLogger(" - PaginationView")
        self._currently_displayed_widgets = {}
        self._current_page: int = -1

        self.lyt = QtWidgets.QVBoxLayout(self)

        self.pages_viewer = PagesViewer()
        self.pages_browser = PagesBrowser(self.get_pages_count(), self.set_current_page)
        self.lyt.addWidget(self.pages_viewer)
        self.lyt.addWidget(self.pages_browser)

    @property
    def widgets_per_page(self) -> int:
        """
        Returns the current amnount of widgets displayed on each pages
        """
        return self._widgets_per_page

    @widgets_per_page.setter
    def widgets_per_page(self, value: int):
        old_value = self._widgets_per_page
        self._widgets_per_page = value

        if old_value != value and self._current_page > -1:
            # Need to place the widgets on the current page one more time to apply change
            self.set_current_page(self._current_page)
            self.pages_browser.pages_count = self.get_pages_count()

    @property
    def currently_displayed_widgets(self) -> dict[int, QtWidgets.QWidget]:
        return self._currently_displayed_widgets.copy()

    def reset_widgets(self):
        """
        Delete all the widgets, but keep data such as max widgets count, widgets per pages
        Remove the currently displayed page too
        """
        self.detach_current_page()
        for index, widget in self._widgets.copy().items():
            if widget != None:
                widget.deleteLater()
            self._widgets[index] = None

        self._widgets.clear()
        self.pages_browser.pages_count = 0

    def set_current_page(self, page_index: int):
        """
        Set the current page to `page_index`
        If there is no page at this index, a new one is created
        """
        if not self.valid_page_index(page_index):
            raise OutOfRangePageError(page_index)

        self.logger.debug(f"Setting current page to index {page_index}")
        self.detach_current_page()
        if page_index == 0:
            for i in range(self.widgets_per_page):
                widget = self.widgets_creator(i)
                self.lyt.addWidget(widget)
                self._widgets[i] = widget
                self._currently_displayed_widgets[i] = widget

        else:
            for i in range(
                (page_index - 1) * self.widgets_per_page,
                page_index * self.widgets_per_page,
            ):
                widget = self.widgets_creator(i)
                self.lyt.addWidget(widget)
                self._widgets[i] = widget
                self._currently_displayed_widgets[i] = widget
        widget = self.widgets_creator(page_index)

    def detach_current_page(self):
        """
        Removes the currently displayed page
        Does NOT delete the page's widgets !
        """
        self.logger.debug(
            f"Detaching currently displayed page (page index={self._current_page})"
        )
        for widget in self.currently_displayed_widgets.values():
            self.lyt.removeWidget(widget)
        self.logger.debug(
            f"Removed {len(self._currently_displayed_widgets)} from layout"
        )
        self._currently_displayed_widgets.clear()
        self._current_page = -1

    def get_widget(self, position: int) -> QtWidgets.QWidget | None:
        """
        Returns the widget (if there is one) placed at `position`.
        If there is not a widget there, returns None

        Exceptions
        ----------
        OutOfRangePositionError: if the position exceed the available positions
        """
        if not self.valid_position(position):
            raise OutOfRangePositionError(position)

        return self._widgets[position]

    def valid_position(self, position: int) -> bool:
        """
        Check if a widget can be placed at `position`

        Parameters
        ----------
        - position(int): the position to check

        Returns
        -------
        - bool: whether a widget can be placed at this position or not
        """
        return position < self.max_widgets_count

    def valid_page_index(self, page_index: int):
        pages_count = self.get_pages_count()
        print(pages_count)
        return page_index + 1 < pages_count

    def get_pages_count(self) -> int:
        """
        Get the total amount of pages
        """
        pages_count = self.max_widgets_count // self.widgets_per_page
        print(f"{self.max_widgets_count=}, {self.widgets_per_page=}")
        rest = self.max_widgets_count % self.widgets_per_page
        if rest:
            pages_count += 1
        print(pages_count)
        return pages_count


class PagesViewer(QtWidgets.QWidget):
    """
    This widget is used by PaginationView class to display the pages and their widgets

    Attributes
    ----------
    - lyt(QVBoxLayout): the layout of this widget
    """

    def __init__(self):
        super().__init__()
        self.lyt = QtWidgets.QVBoxLayout()


class PagesBrowser(QtWidgets.QWidget):
    """
    A QWidget used by PaginationView class to show a page browser\n
    Every page has an attribuated button, and clicking on this button show the page.

    Attributes
    ----------
    - pages_count(int):
        the numbers of pages. changing the value of this property will refresh the widget
    - callable(func):
        the function that will be called when a page button is clicked. Should be the PaginationView page switching method, changing the value of this property will refresh the widget
    - start_at_zero(bool):
        whether to start pages numbers at 0 instead of 1, changing the value of this property will refresh the widget
    - lyt(QHBoxLayout): the layout of this widget
    - logger(logging.Logger):
        the logger

    Methods
    -------
    - gen_buttons(self):
        Clear the layout, remove the previous buttons and create new ones
    """

    def __init__(self, pages_count: int, callable, start_at_zero: bool = False):
        """
        Parameters
        ----------
        - pages_count(int):
            the amount of pages
        - callable(func):
            the function that will be called when a page button is clicked. Should be the PaginationView page switching method
        - start_at_zero(bool=False):
            whether to start pages numbers at 0 instead of 1
        """
        super().__init__()
        self._pages_count = pages_count
        self._pages_buttons = []
        self._callable = callable
        self._start_at_zero = start_at_zero

        self.logger = getLogger(" - PaginationView - PagesBrowser")
        self.lyt = QtWidgets.QHBoxLayout(self)
        self.gen_buttons()

    @property
    def pages_count(self):
        return self._pages_count

    @pages_count.setter
    def pages_count(self, value: int):
        self.pages_count = value
        self.gen_buttons()

    @property
    def callable(self):
        return self._callable

    @callable.setter
    def callable(self):
        self.callable = callable
        self.gen_buttons()

    @property
    def start_at_zero(self) -> bool:
        return self._start_at_zero

    @start_at_zero.setter
    def start_at_zero(self, value: bool):
        self.start_at_zero = value
        self.gen_buttons()

    def _remove_buttons(self):
        """
        Clear the pages buttons layout
        """
        for button in self._pages_buttons:
            self.lyt.removeWidget(button)
        self.logger.debug(f"Removed {len(self._pages_buttons)} buttons from layout !")
        self._pages_buttons.clear()

    def gen_buttons(self):
        """
        Clear the layout and create new pages buttons.
        """
        self.logger.debug("Removing existing buttons and generating new ones...")
        self._remove_buttons()
        for i in range(self.pages_count):
            button = QtWidgets.QPushButton(str(i) if self.start_at_zero else str(i + 1))
            if callable:
                button.clicked.connect(lambda index=i: self.callable(index))
            self.lyt.addWidget(button)
            self._pages_buttons.append(button)


class OutOfRangePositionError(Exception):
    """
    Commonly raised when trying to get/place a widget at a position out of range of the maximum positions availables
    """

    def __init__(self, position: int):
        super().__init__(f"Widget position {position} is out of range !")


class OutOfRangePageError(Exception):
    """
    Commonly raised when trying to get/place a page at a position out of range of the maximum positions availables
    """

    def __init__(self, page_index: int):
        super().__init__(f"Page at index {page_index} is out of range !")
