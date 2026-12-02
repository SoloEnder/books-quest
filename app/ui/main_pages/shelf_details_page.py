import logging
import uuid

import shiboken6
from PySide6 import QtCore, QtGui, QtWidgets

from app.src import api, book_sys
from app.ui import my_widgets_pagination_view
from app.ui.main_pages import base_page, book_details_page
from app.ui.main_pages.shelfs_view_page import DefaultShelfWidget, ShelfWidget
from app.utils import utils_funcs
from app.utils.contexts import SortsOptions


class UnknownChildrenError(Exception):
    def __init__(self, children):
        """
        Exception usually raised when the type of one of the `Shelf` children is not supported
        """
        super().__init__()
        self.msg = f"Unknown shelf children type : {type(children)}"

    def __str__(self):
        return self.msg


class ShelfDetailsPage(base_page.BasePage):
    def __init__(
        self,
        parent: QtWidgets.QWidget | None,
        shelf_id: uuid.UUID,
        api: api.API,
    ):

        super().__init__(parent, api)
        self.PAGE_NAME = "SHELF_DETAILS_PAGE"
        self.shelf = (
            self.books.books_handler.default_shelf
            if shelf_id == self.books.books_handler.default_shelf.id
            else self.books.books_handler.shelves[str(shelf_id)]
        )  # Getting the shelf object

        self.books_search_result: book_sys.BooksList = []  # Used to store search results
        self.shelves_search_result: book_sys.ShelvesList = []  # Used to store search results
        self.qt_signals.connect_to_signal("shelf_removed_sg", self.remove_deleted_shelf)
        self.qt_signals.connect_to_signal("book_removed_sg", self.remove_deleted_book)
        # logger
        self.logger = logging.getLogger(__name__)

        # Widgets
        self.fix_min_exp_sp = (
            QtWidgets.QSizePolicy.Policy.Fixed,
            QtWidgets.QSizePolicy.Policy.Fixed,
        )
        utils_funcs.load_and_set_ss(
            self.res_files.get_res("assets.qss.shelf_details_page"),
            widget=self,
            logger=self.logger,
        )
        if self.shelf != self.books.books_handler.default_shelf:
            self.shelf_basic_infos_w = BasicShelfInfosWidget(
                self.shelf,
                self.api,
            )

        else:
            self.shelf_basic_infos_w = DefaultShelfWidget(self.shelf, self.api)
        self.shelf_basic_infos_w.sub_widget.view_b.setVisible(False)
        self.shelf_content_widgets = []
        self.research_result_widgets = []
        self.search_le = QtWidgets.QLineEdit()
        self.search_le.setProperty("role", "SearchField")
        self.search_le.setObjectName("SearchInShelfField")
        self.search_le.setPlaceholderText(self.langs.tr("shared.actions.search.base"))
        self.search_le.setSizePolicy(*self.fix_min_exp_sp)
        self.search_le.setMinimumWidth(200)
        self.search_le.setClearButtonEnabled(True)
        self.search_le.returnPressed.connect(
            lambda: self.search_books(self.search_le.text())
        )
        self.search_le.textEdited.connect(self.exit_search)

        # widgets pages view handler
        self.widgets_pagination_view_handler = (
            my_widgets_pagination_view.MyWidgetsPaginationView(
                parent=self,
                api=self.api,
                max_loadables_pages_count=5,
                widgets_by_page_count=10,
                widgets=[],
            )
        )
        self.sep = QtWidgets.QFrame()
        self.sep.setFrameShape(QtWidgets.QFrame.Shape.VLine)
        self.widgets_pagination_view_handler.setObjectName("ShelfContentViewer")
        self.widgets_pagination_view_handler.nothing_to_show_page.edit_label_text(
            self.langs.tr("shared.msg.nothing_to_show")
        )
        self.add_book_b = QtWidgets.QPushButton(
            self.langs.tr("shared.actions.book_creation")
        )
        self.add_book_b.clicked.connect(
            lambda: self.qt_signals.emit_signal(
                "switch_page_sg", "BOOK_CREATION_PAGE", True, {}
            )
        )
        self.add_shelf_b = QtWidgets.QPushButton(
            self.langs.tr("shared.actions.shelf_creation")
        )
        self.add_shelf_b.clicked.connect(
            lambda: self.qt_signals.emit_signal(
                "switch_page_sg", "SHELF_CREATION_PAGE", True, {}
            )
        )
        self.widgets_pagination_view_handler.nothing_to_show_page.main_lyt.addWidget(
            self.add_book_b, 1, 0, QtGui.Qt.AlignmentFlag.AlignCenter
        )
        self.widgets_pagination_view_handler.nothing_to_show_page.main_lyt.addWidget(
            self.add_shelf_b, 2, 0, QtGui.Qt.AlignmentFlag.AlignCenter
        )
        # -- Sort shelves widgets --
        self.sort_items_dropdown = QtWidgets.QComboBox(editable=False)
        self.sort_items_dropdown.addItem(
            self.langs.tr("sort_options.name_az"), SortsOptions.NAME_AZ
        )
        self.sort_items_dropdown.addItem(
            self.langs.tr("sort_options.name_za"), SortsOptions.NAME_ZA
        )
        self.sort_items_dropdown.addItem(
            self.langs.tr("sort_options.most_recent"), SortsOptions.MOST_RECENT
        )  # to tr
        self.sort_items_dropdown.addItem(
            self.langs.tr("sort_options.least_recent"), SortsOptions.LEAST_RECENT
        )  # to tr
        self.sort_items_dropdown.setCurrentIndex(2)
        self.sort_items_dropdown.currentIndexChanged.connect(self.__sort_items)
        # Generating shelf content widget
        self.sort_items()

        # Adding widgets to layout
        self.main_lyt.addWidget(
            self.search_le, 0, 2, QtCore.Qt.AlignmentFlag.AlignRight
        )
        self.main_lyt.addWidget(
            self.sort_items_dropdown, 1, 2, QtCore.Qt.AlignmentFlag.AlignRight
        )
        self.main_lyt.addWidget(
            self.shelf_basic_infos_w, 2, 0, QtCore.Qt.AlignmentFlag.AlignTop
        )
        self.main_lyt.addWidget(self.sep, 2, 1)
        self.main_lyt.addWidget(self.widgets_pagination_view_handler, 2, 2)

    def __sort_items(self, index):
        """
        The only purpose of this function is to be called by the `sort options` dropdown every time its value change
        """
        self.sort_items(self.sort_items_dropdown.currentData())

    def sort_items(
        self,
        sort_option: SortsOptions | None = None,
    ):
        """
        Sort the subshelves/books of this shelf using `sort_option`

        Parameters
        ----------
        - sort_option(SortsOptions): the option used to sort the books & shelves
        """
        self.logger.debug(f"{sort_option=}")
        sort_option = sort_option or self.sort_items_dropdown.currentData()
        sorted_items = []
        self.logger.debug(f"{sort_option=}")
        items_to_sort = (
            self.books_search_result + self.shelves_search_result
            or self.shelf.books + self.shelf.children_shelves
        )  # Use search result or shelf shelves and books

        if sort_option == SortsOptions.NAME_AZ:
            self.logger.info("Sorting shelf content by title (A-Z)...")
            sorted_items = self.books.books_handler.sort_by_titles(items_to_sort)

        elif sort_option == SortsOptions.NAME_ZA:
            self.logger.info("Sorting shelf content by title (Z-A)...")
            sorted_items = self.books.books_handler.sort_by_titles(
                items_to_sort, reverse=True
            )

        elif sort_option == SortsOptions.MOST_RECENT:
            self.logger.info("Sorting shelf content by most recent...")
            sorted_items = self.books.books_handler.sort_by_creation_date(
                items_to_sort, reverse=True
            )

        elif sort_option == SortsOptions.LEAST_RECENT:
            self.logger.info("Sorting shelf content by least recent...")
            sorted_items = self.books.books_handler.sort_by_creation_date(items_to_sort)

        else:
            self.logger.error(f"Got unexpected sort option '{sort_option}'")
        self.shelf_children_items = sorted_items

        items_widgets = self.create_children_widgets(sorted_items, [])  # type: ignore
        self.widgets_pagination_view_handler.widgets = items_widgets

    def create_children_widgets(
        self, books: book_sys.BooksList, shelves: book_sys.ShelvesList
    ):
        """
        Generate widget ('BookWidget') for every book ('book_sys.Book') in the books argument
        """
        children_widgets = []
        children_obj = []
        children_obj.extend(shelves)
        children_obj.extend(books)
        for object in children_obj:
            widget = None
            if isinstance(object, book_sys.Book):
                widget = book_details_page.PagedBookWidget(
                    object,
                    self.api,
                )

            if isinstance(object, book_sys.Shelf):
                widget = ShelfWidget(
                    object,
                    self.api,
                )
            children_widgets.append(widget)

        return children_widgets

    def generate_widgets_pages(self):
        """
        Generate and place the books widget into a pagination view
        """

        self.children_widget = self.create_children_widgets(
            self.shelf.books, self.shelf.children_shelves
        )
        self.widgets_pagination_view_handler.widgets = self.children_widget

    @QtCore.Slot(str)
    def search_books(self, given_input: str):

        if given_input:
            # Editing the message displayed on the nothing_to_show page
            self.widgets_pagination_view_handler.nothing_to_show_page.edit_label_text(
                self.langs.tr("shared.msg.no_search_result")
            )

            self.qt_signals.emit_signal(
                "edit_progress_msg", self.langs.tr("shared.msg.search_in_progress")
            )
            self.books_search_result = self.books.books_handler.get_obj(
                self.shelf.books, title=(given_input, False, False)
            )
            self.shelves_search_result = self.books.books_handler.get_obj(
                self.shelf.children_shelves, title=(given_input, False, False)
            )
            print(f"{self.shelves_search_result=} after search")
            self.logger.info(
                f"Found {len(self.books_search_result)} books and {len(self.shelves_search_result)} shelves which matches with the query"
            )

            if self.books_search_result or self.shelves_search_result:
                self.sort_items()

            else:
                self.widgets_pagination_view_handler.widgets = []
            self.qt_signals.emit_signal("edit_progress_msg", " ")

    @QtCore.Slot()
    def exit_search(self):

        if not self.search_le.text():
            for widget in self.shelf_content_widgets:
                if shiboken6.isValid(widget):
                    widget.deleteLater()

            self.shelf_content_widgets = self.create_children_widgets(
                list(self.shelf.books),
                list(self.shelf.children_shelves),
            )
            self.widgets_pagination_view_handler.widgets = self.shelf_content_widgets

            for widget in self.research_result_widgets:
                widget.deleteLater()

            # -- Clear search result data --
            self.research_result_widgets.clear()
            self.books_search_result.clear()
            self.shelves_search_result.clear()

            self.widgets_pagination_view_handler.nothing_to_show_page.edit_label_text(
                self.langs.tr("shelf.msg.empty_shelf")
            )

    @QtCore.Slot(str)
    def remove_deleted_shelf(self, shelf_id: str):
        """
        Remove shelf that has `shelf_id` as ID from the shelves result if it's there.
        That prevent from having deleted shelves in the search results.
        """
        deleted: bool = False
        for index, shelf in enumerate(self.shelves_search_result.copy()):
            if shelf.str_id() == shelf_id:
                del self.shelves_search_result[index]
                deleted = True
                break

        if deleted:
            self.logger.info(
                f"Detected and removed invalid shelf (ID={shelf_id}) from shelves search results"
            )

    @QtCore.Slot(str)
    def remove_deleted_book(self, book_id: str):
        """
        Remove book that has `book_id` as ID from the books result if it's there.
        That prevent from having deleted books in the search results.
        """
        self.logger.debug(f"{book_id=}")
        deleted: bool = False
        for index, book in enumerate(self.books_search_result.copy()):
            if book.str_id() == book_id:
                del self.books_search_result[index]
                deleted = True
                break

        if deleted:
            self.logger.info(
                f"Detected and removed invalid book (ID={book_id}) from books search results"
            )


class BasicShelfInfosWidget(ShelfWidget):
    def __init__(
        self,
        shelf: book_sys.Shelf,
        api: api.API,
    ):
        super().__init__(shelf, api)
        self.sub_widget.delete_b.clicked.disconnect(self.delete_shelf)
        self.sub_widget.delete_b.clicked.connect(self.delete_shelf)
        self.sub_widget.view_b.hide()

    @QtCore.Slot()
    def delete_shelf(self):
        """
        An override of the `delete_shelf` method, which do basically the same, without deleting this widget from the widgets pagination handler, since there is *no* pagination handler
        """
        self.qt_signals.emit_signal(
            "edit_progress_msg", self.langs.tr("shelf.msg.shelf_deletion", count=1)
        )
        self.logger.error(f"Deleting 1 Shelf (ID={self.shelf.id})...")
        try:
            self.books.delete_shelf(self.shelf)

        except book_sys.BooksShelfNotFoundError:
            self.logger.error(
                f"Unable to delete Shelf (ID={self.shelf.id}) : Shelf not found !"
            )
            self.qt_signals.emit_signal(
                "notify_sg", "error", "", self.langs.tr("shelf.msg.shelf_not_found"), ""
            )
            self.qt_signals.emit_signal("edit_progress_msg", " ")

        except Exception:
            self.logger.exception(
                f"Unable to delete Shelf (ID={self.shelf.id}) due to the following exception : "
            )
            self.qt_signals.emit_signal("notify_sg", "error", "", "", "")
            self.qt_signals.emit_signal("edit_progress_msg", " ")

        else:
            self.qt_signals.emit_signal("edit_progress_msg", " ")
            self.qt_signals.emit_signal("close_page_sg")
