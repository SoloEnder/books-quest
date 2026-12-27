import json
import logging
import os
import shutil
import uuid
from datetime import datetime

from PIL.Image import Image
from PySide6 import QtWidgets

from app.src import book_sys
from app.src.book_sys import Book, ReadingSession, Shelf
from app.src.services import qt_signals, res_files
from app.utils import contexts, images_tools
from app.utils.compat import BooksDataCompat


class BooksService:
    def __init__(
        self,
        res_file: res_files.ResourcesFilesService,
        qt_signals: qt_signals.QtSignalsService,
    ):
        self.books_handler = book_sys.BooksHandler()
        self.res_files_api = res_file
        self.qt_signals = qt_signals
        self.logger = logging.getLogger(f"{__name__}-BooksService")
        self.books_data_updater = (
            BooksDataCompat()
        )  # A utility class that update books data
        self._default_metadata = {
            "books": {"count": 0, "version": 3},
            "shelves": {"count": 0, "version": 2},
            "metadata_version": 1,
        }  # Defauls values in case the default metadata load fails
        self.metadata = {}  # Hold the library metadata

    def get_session_stats(
        self, book: book_sys.Book, reading_session: book_sys.ReadingSession
    ) -> dict[str, float]:
        """
        Return some usefull stats about a reading session:
            - Reading speed (in pages/s)
            - Remaining time (in seconds)

        Note that the values are not rounded, and are in `float`
        """
        # -- Get reading speed, in pages/seconds --
        read_pages_per_sec = (
            reading_session.pages_read / reading_session.duration
            if reading_session.duration
            else 0
        )

        # -- Estimated Remaining reading time for the book in seconds
        remaining_reading_time = (
            (book.tot_pages - book.read_pages) / read_pages_per_sec
            if read_pages_per_sec > 0
            else 0
        )

        return {
            "reading_speed": read_pages_per_sec,
            "remaining_reading_time": remaining_reading_time,
        }

    def add_reading_session(
        self, book: book_sys.Book, reading_session: book_sys.ReadingSession
    ):
        """
        Add `reading_session` to `book`.
        Emit an "session_added_sg" signal
        """
        book.add_reading_session(reading_session)
        self.qt_signals.emit_signal(
            "session_added_sg", book.str_id(), reading_session.session_id
        )

    def new_reading_session(
        self,
        book: book_sys.Book,
        start_date: book_sys.ReadingSessionTime,
        end_date: book_sys.ReadingSessionTime,
        duration: int,
        start_page: int = 0,
        end_page: int = 0,
    ):
        """
        Creates and add an new reading session to this `Book`

        Parameters
        ----------
        - start_date (ReadingSessionTime): the begining date of the reading session
        - end_date (ReadingSessionTime): the end date of the reading session
        - duration (int): the duration of the reading session (in seconds)
        - start_page (int=0): the page where the reading session started
        - end_page (int=0): the page where the reading session end
        """
        session = book_sys.ReadingSession(
            start_date, end_date, duration, start_page, end_page
        )
        self.add_reading_session(book, session)

    def new_book(self, **books_infos):
        """
        Create and add an instance of `Book` to the books handler
        """
        self.books_handler.new_book(**books_infos)
        self.qt_signals.emit_signal("book_added_sg", str(books_infos["id"]))

    def new_shelf(self, **shelf_infos):
        """
        Create a Shelf object and add it to the books handler
        """
        self.books_handler.new_shelf(**shelf_infos)
        self.qt_signals.emit_signal("shelf_added_sg", str(shelf_infos["id"]))

    def set_cover_for(
        self,
        object_id: str,
        cover_path: str,
        parent_folder: str,
        cover_exists_ok: bool = False,
    ):
        """
        Copy the object cover, rename it withe it's ID and save it.

        Parameters
        ----------
        - object_id (str): the object ID (probably a Book or a Shelf)
        - cover_path (str): the source cover path.
        - parent_folder (str): the folder where to copy the cover file.
        - cover_exists_ok (bool=False): wether to check if a cover is already assigned to this ID in `parent_folder`

        Raises
        - FileExistsError: if `cover_exists_ok` is `True` and a cover is already assigned to this ID

        """

        # Constructs final cover path
        cover_dest_path = os.path.join(
            parent_folder,
            f"{object_id}.png",
        )

        if cover_exists_ok and os.path.exists(cover_dest_path):
            raise FileExistsError(
                f"A cover file for object (ID={object_id}) already exists !"
            )

        # Copying to destination
        shutil.copy(cover_path, cover_dest_path)

    def set_cover_for_book(
        self,
        book_id: str,
        cover_path: str | None = None,
        check_book_exists: bool = False,
        cover_exists_ok: bool = False,
    ):
        """
        Copy the book cover to the app internal covers folder

        Parameters
        ----------
        - book_id (str): the book ID
        - cover_path (str|None): the original cover path. If not given or equal to `None`, then the app tries to find an image named 'book_cover.png' in the temporary folder
        - check_book_existence (bool=False): wether to check if a Book with this ID exists in the BooksHandler
        - cover_exists_ok (bool=False): wether to check if a cover is already assigned to this ID

        Raises
        - BookNotFoundError: if `check_book_existence` is `True` and the book is not found in the BooksHandler
        - FileNotFoundError: if `cover_path` is not found or no cover is found in the temporary folder
        - FileExistsError: if `cover_exists_ok` is `True` and a cover is already assigned to this ID

        """

        # If books exitences checking is enabled
        if check_book_exists and not self.books_handler.books.get(book_id):
            raise book_sys.BookNotFoundError(book_id)

        default_cover_path = os.path.join(
            self.res_files_api.get_res("tmp"), "book_cover.png"
        )

        # Copying to destination
        self.set_cover_for(
            book_id,
            cover_path or default_cover_path,
            self.res_files_api.get_res("data.user.books.covers"),
            cover_exists_ok,
        )

    def set_cover_for_shelf(
        self,
        shelf_id: str,
        cover_path: str | None = None,
        check_shelf_exists: bool = False,
        cover_exists_ok: bool = False,
    ):
        """
        Copy the book cover to the app internal covers folder

        Parameters
        ----------
        - shelf_id (str): the Shelf ID
        - cover_path (str|None): the original cover path. If not given or equal to `None`, then the app tries to find an image named 'shelf_cover.png' in the temporary folder
        - check_shelf_existence (bool=False): wether to check if a Shelf with this ID exists in the BooksHandler
        - cover_exists_ok (bool=False): wether to check if a cover is already assigned to this ID

        Raises
        - BookShelfNotFoundError: if `check_shelf_existence` is `True` and the book is not found in the BooksHandler
        - FileNotFoundError: if `cover_path` is not found or no cover is found in the temporary folder
        - FileExistsError: if `cover_exists_ok` is `True` and a cover is already assigned to this ID

        """
        # If books exitences checking is enabled
        if check_shelf_exists and not self.books_handler.shelves.get(shelf_id):
            raise book_sys.BooksShelfNotFoundError(shelf_id)

        default_cover_path = os.path.join(
            self.res_files_api.get_res("tmp"), "shelf_cover.png"
        )

        # Copying to destination
        self.set_cover_for(
            shelf_id,
            cover_path or default_cover_path,
            self.res_files_api.get_res("data.user.bookshelves.covers"),
            cover_exists_ok,
        )

    def select_cover(self, save_path: str):
        """
        Display an file picker and prepare (copying to the app location, and redimensioning it) the selected image that be used as cover

        Parameters
        ----------
        - save_path (str): the path where to save the prepared cover

        Returns
        -------
        - tuple[str, PIL.Image.Image]: the filepath to the prepared image, and the prepared Image object
        - None: if no image is selected by the user
        """
        infos = images_tools.select_image()
        self.logger.debug(f"User selected image with {infos=}")

        if infos and infos[0]:
            final_infos = images_tools.prepare_image(
                infos[0],
                save_path,
            )
            return final_infos

    def select_book_cover(self) -> tuple[str, Image] | None:
        """
        Display an file picker and prepare (copying to the app location, and redimensioning it) the selected image that be used as cover

        Returns
        -------
        - tuple[str, PIL.Image.Image]: the filepath to the prepared image, and the prepared Image object
        - None: if no image  is selected by the user
        """
        return self.select_cover(
            os.path.join(self.res_files_api.get_res("tmp"), "book_cover.png")
        )

    def select_shelf_cover(self) -> tuple[str, Image] | None:
        """
        Display an file picker and prepare (copying to the app location, and redimensioning it) the selected image that be used as cover

        Returns
        -------
        - tuple[str, PIL.Image.Image]: the filepath to the prepared image, and the prepared Image object
        - None: if no image  is selected by the user
        """
        return self.select_cover(
            os.path.join(self.res_files_api.get_res("tmp"), "shelf_cover.png")
        )

    def edit_shelf_with_id(self, shelf_id: str, **shelf_data):
        """
        Edit the informations of the Shelfw that has `shelf_id`

        Parameters
        ----------
        - shelf_id (Shelf): the ID of the shelf to edit
        - **shelf_data: The new data of the shelf
        """
        shelf = self.books_handler.shelves.get(shelf_id)

        # Shelf don't exists
        if not shelf:
            raise book_sys.BooksShelfNotFoundError(shelf_id)

        self.edit_shelf(shelf, False, **shelf_data)

    def edit_shelf(
        self,
        shelf: book_sys.Shelf,
        replace_old_ref: bool = True,
        **shelf_data,
    ):
        """
        Edit the informations of `shelf`

        Parameters
        ----------
        - shelf (Shelf): the shelf to edit
        - replace_old_ref (bool=True): Wehter to replace `shelf` variable by the edited Shelf
        - **shelf_data: The new data of the shelf
        """

        self.logger.debug(f"Editing Shelf (ID={shelf.id})")
        # Remove from parents/child
        shelf.remove_from_books()
        shelf.remove_from_child_shelves()
        shelf_data["parents_shelves"] = shelf._parent_shelves.copy()
        shelf.remove_from_parents()

        # Creating the edited shelf
        new_shelf = self.books_handler.create_shelf(
            **shelf_data
        )  # Adding to the default shelf
        self.books_handler.edit_shelf(shelf.str_id(), new_shelf)  # Applying the edition
        if replace_old_ref:
            shelf = new_shelf

        self.qt_signals.emit_signal("shelf_edited_sg", shelf.str_id())

    def edit_book_with_id(self, book_id: str, **books_data):
        """
        Replaces the data of the Book that has `book_id` for id with the new `books_data`

        Parameters
        ----------
        - book_id (Book): the ID of the book to edit
        - **books_data: the new data of the book

        Raises
        ------
        BookNotFoundError: if no Book has this ID
        """
        book = self.books_handler.books.get(str(book_id))

        if not book:
            raise book_sys.BookNotFoundError(book_id)

        return self.edit_book(book, False, **books_data)

    def edit_book(
        self,
        book: book_sys.Book,
        replace_old_ref: bool = True,
        **books_data,
    ):
        """
        Replaces the data of `Book` with the new `books_data`

        Parameters
        ----------
        - book (Book): the book to edit
        - replace_original_ref (bool=True): wether to replace the reference of the old book (the one before the edition) by the new
        - **books_data: the new data of the book

        Raises
        ------
        BookNotFoundError: if this Book does not exists
        """
        book.delete_from_parents()  # Removes from all the parent to allow proper reset
        new_book = self.books_handler.create_book(**books_data)
        self.books_handler.edit_book(book.id, new_book)

        if replace_old_ref:
            book = new_book

        self.qt_signals.emit_signal("book_edited_sg", book.str_id())

    def get_cover_path(
        self,
        object: book_sys.Shelf | book_sys.Book,
        return_default: bool = True,
        raise_file_not_found: bool = False,
    ) -> str | None:
        """
        Constructs and returns the path to the `object` (an `Shelf`/`Book` instance) cover file.

        Parameters
        ----------
        - shelf (book_sys.Shelf|book_sys.Book): the shelf/book object
        - return_default (bool=True): whether to return the default cover path if the constructed path does not exists
        - raise_file_not_found (bool): whether to raise `FileNotFoundError` instead of returning `None` if the constructed path does not exists and `return_default=False`
        NOTE : `return_default` has always priority over `raise_file_not_found`
        """
        if isinstance(object, book_sys.Book):
            excepted_path = (
                os.path.join(
                    self.res_files_api.get_res("data.user.books.covers"),
                    object.str_id(),
                )
                + ".png"
            )
            default_cover = self.res_files_api.get_res("assets.defaults_covers.book")

        elif isinstance(object, book_sys.Shelf):
            excepted_path = (
                os.path.join(
                    self.res_files_api.get_res("data.user.bookshelves.covers"),
                    object.str_id(),
                )
                + ".png"
            )
            default_cover = self.res_files_api.get_res("assets.defaults_covers.shelf")

        else:
            raise TypeError(f"Could not get cover for object of type {type(object)}")

        if not os.path.exists(excepted_path):
            if return_default:
                return default_cover

            if raise_file_not_found:
                raise FileNotFoundError(
                    f"No cover file found for Book/Shelf (ID={object.str_id()}) at '{excepted_path}' !"
                )

            return None

        return excepted_path

    def get_shelf_cover_path(
        self,
        shelf: book_sys.Shelf,
        return_default: bool = True,
        raise_file_not_found: bool = False,
    ) -> str | None:
        """
        Constructs and returns the path to the `shelf` cover file.

        Parameters
        ----------
        -shelf (book_sys.Shelf): the shelf object
        -return_default (bool=True): whether to return the default cover path if the constructed path does not exist
        - raise_file_not_found (bool): whether to raise `FileNotFoundError` instead of returning `None` if the constructed path does not exists and `return_default=False`
        NOTE : `return_default` has always priority over `raise_file_not_found`
        """
        return self.get_cover_path(shelf, return_default, raise_file_not_found)

    def get_book_cover_path(
        self,
        book: book_sys.Book,
        return_default: bool = True,
        raise_file_not_found: bool = False,
    ):
        """
        Constructs and returns the path to the `book` cover file.

        Parameters
        ----------
        - book (book_sys.Book): the book object
        - return_default (bool=True): whether to return the default cover path if the constructed path does not exist
        - raise_file_not_found (bool): whether to raise `FileNotFoundError` instead of returning `None` if the constructed path does not exists and `return_default=False`
        NOTE : `return_default` has always priority over `raise_file_not_found`
        """
        return self.get_cover_path(book, return_default, raise_file_not_found)

    def delete_book(self, book: book_sys.Book, del_ref: bool = True):
        """
        Remove `book` and all its data

        Parameters
        ----------
        - book (Book) the book to delete
        - del_ref (bool=True): whether to delete the reference too

        Raises
        ------
        - BookNotFoundError: if the book does not exists
        """
        self.books_handler.delete_book(book.str_id())
        book_cover_path = self.get_book_cover_path(book, return_default=False)
        book_id = book.id

        if del_ref:
            del book

        if book_cover_path:
            self.logger.debug(f"Deleting cover of book (ID={book_id})...")
            self.res_files_api.delete(book_cover_path)
            self.qt_signals.emit_signal("book_removed_sg", str(book_id))
            return

        self.logger.warning(f"Could not find cover for book (ID={book_id})")
        self.qt_signals.emit_signal("book_removed_sg", str(book_id))

    def delete_book_with_id(self, book_id: str, del_ref: bool = False):
        """
        Remove book that's ID is `book_id` and all its data

        Parameters
        ----------
        - book_id (str): the ID of the book to delete
        - del_ref (bool=True): whether to delete the reference too

        Raises
        -------
        - BookNotFoundError: If the book does not exists
        """
        book = self.books_handler.get_books(id=(book_id, True, True))
        return self.delete_book(book[0], del_ref)

    def delete_shelf(self, shelf: book_sys.Shelf, del_ref: bool = True):
        """
        Removes `shelf` and all its data.

        Parameters
        ----------
        - shelf (Shelf): the shelf to remove
        - del_ref (bool): whether to delete the reference too.

        Raises
        ------
        - BooksShelfNotFoundError: if the shelf does not exists
        """
        self.books_handler.delete_shelf(shelf.id)
        # Delete cover path
        cover_path = self.get_shelf_cover_path(shelf, return_default=False)

        shelf_id = shelf.str_id()
        if del_ref:
            del shelf

        if cover_path:
            self.logger.debug(f"Deleting cover of shelf (ID={shelf_id}")
            self.res_files_api.delete(cover_path)
            self.qt_signals.emit_signal("shelf_removed_sg", str(shelf_id))
            return

        self.logger.warning(f"Could not find cover file for shelf (ID={shelf_id}")
        self.qt_signals.emit_signal("shelf_removed_sg", str(shelf_id))

    def delete_shelf_with_id(self, shelf_id: str, del_ref: bool = True):
        """
        Removes the shelf that's ID is `shelf_id` and all its data

        Parameters
        ----------
        - shelf_id (str): the ID of the shelf
        - del_ref (bool): whether to delete the reference of the shelf

        Raises
        ------
        - BooksShelfNotFoundError: if no shelf with this ID exists
        """
        result = self.books_handler.get_shelfs(id=(shelf_id, True, True))

        if not result:
            raise book_sys.BooksShelfNotFoundError(shelf_id)

        return self.delete_shelf(result[0], del_ref)

    def save_library_metadata(self, filepath: str, raise_exception: bool = False):
        """
        Save the library metadata to a file

        Parameters
        ----------
        - filepath : the path to the file where the data will be saved
        - raise_exception : a flag that tell if exceptions must be logged or raised
        """
        self.fix_meta()
        try:
            with open(filepath, "w") as f:
                json.dump(self.metadata, f)

        except TypeError:
            if raise_exception:
                raise
            self.logger.error(
                f"Failed to save metadata to {filepath} : Metadata contain non json serializable objects !"
            )

        except Exception:
            if raise_exception:
                raise
            self.logger.exception(
                f"Failed to save metadata to {filepath} due to the following exception :"
            )

    def load_library_metadata(self, path: str, raise_exception: bool = False):
        """
        Load the library metadata

        Parameters
        ----------
        - path(str): the path where is located the metadata file
        - raise_exception(bool=True): a flag that tell if excpetions must be ignored and logged or raised

        If the raise_exception is set to `False` and the metadata load fails,
        then the value of `_default_metadata` attribute is used.
        """
        try:
            with open(path, "r") as f:
                self.metadata = json.load(f)

        except json.JSONDecodeError:
            if raise_exception:
                raise
            self.logger.error(
                f"Failed to load metadata file : File at {path} is corrupted !"
            )
            self.metadata = self._default_metadata

        except FileNotFoundError:
            if raise_exception:
                raise
            self.logger.error(
                f"Failed to load metadata file : File at {path} does not exists !"
            )
            self.metadata = self._default_metadata

        except Exception:
            if raise_exception:
                raise
            self.logger.exception(
                "Failed to load metadata file due to the following exception :"
            )
            self.metadata = self._default_metadata

    def _serialize_reading_sessions(self, book: Book) -> list[dict]:
        """
        Serialize non json serializable elements in the readings session of a Book, such as `datetime`
        Return the result into a list of dict (each dict is the serialized data of a reading session)
        """
        data = []
        for session in book.reading_sessions.values():
            session_data = session.get_data()
            session_data["start_date"] = session_data["start_date"].strftime(
                contexts.ISO_8601_DATE_FMT["date"]
            )
            session_data["end_date"] = session_data["end_date"].strftime(
                contexts.ISO_8601_DATE_FMT["date"]
            )
            data.append(session_data)

        return data

    def _deserialize_reading_sessions(
        self, reading_sessions: list[dict]
    ) -> list[ReadingSession]:
        """
        Deserialize a list of sessions data
        Returns a list of `ReadingSession` objects made with `reading_session`
        """
        deserialized_data = []

        for session_data in reading_sessions:
            start_date = datetime.strptime(
                session_data["start_date"], contexts.ISO_8601_DATE_FMT["date"]
            )
            end_date = datetime.strptime(
                session_data["end_date"], contexts.ISO_8601_DATE_FMT["date"]
            )
            del session_data["start_date"]
            del session_data["end_date"]
            session = ReadingSession(
                **session_data, start_date=start_date, end_date=end_date
            )
            deserialized_data.append(session)
        return deserialized_data

    def load_books(self, custom_path: str | None = None) -> list[dict]:
        """
        Loads and return books data from a file.

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        """
        filepath = custom_path or self.res_files_api.get_res("data.user.books.books")
        caught_exception: bool = False
        error_message = ""

        data = []

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

        except FileNotFoundError:
            caught_exception = True
            error_message = "Failed to load books : Save file not found !"
            self.logger.error(error_message)

        except json.JSONDecodeError:
            caught_exception = True
            error_message = "Failed to load books : Save file is corrupted !"
            self.logger.error(error_message)

        except Exception:
            caught_exception = True
            error_message = "Failed to load books !"
            self.logger.exception("Failed to load books du to exception : ")

        # -- Show error pop-up if an error has been caught
        if caught_exception:
            QtWidgets.QMessageBox.warning(
                None,
                "Settings Error",
                error_message,
            )

        return data

    def get_books_data(self, books: book_sys.BooksList | None = None) -> list[dict]:
        """
        Returns the data of a list of books.
        The data are pure Python objects, without any subclass

        Parameters
        ----------
        - books (BooksList|None=None): a list of the book objects, if not given/equal to None, then the books handler books are used
        """
        books = books or self.books_handler.default_shelf.books
        data = []

        for book in books:
            book_data = book.get_infos()
            # -- Converting book `id` into a string
            book_data["id"] = book.str_id()

            # -- Convert 'creation_date' attribut into a string --
            book_data["creation_date"] = book_data["creation_date"].strftime(
                contexts.ISO_8601_DATE_FMT["date_time"]
            )

            # -- Convert reading start/end date into strings --
            if book_data["starting_read_date"]:
                book_data["starting_read_date"] = book_data[
                    "starting_read_date"
                ].strftime(contexts.ISO_8601_DATE_FMT["date"])

            if book_data["end_read_date"]:
                book_data["end_read_date"] = book_data["end_read_date"].strftime(
                    contexts.ISO_8601_DATE_FMT["date"]
                )
            # --------------------------------------------------
            book_data["parents_shelves_ids"] = []

            for shelf in book_data["parents_shelves"]:
                if shelf != self.books_handler.default_shelf:
                    book_data["parents_shelves_ids"].append(shelf.str_id())

            del book_data["parents_shelves"]

            book_data["reading_state"] = book.reading_state.value

            # Serialize reading sessions
            book_data["reading_sessions"] = self._serialize_reading_sessions(book)
            book_data = self.books_handler._remove_empty_items(book_data)
            data.append(book_data)

        return data

    def add_books_from_data(self, books_data: list[dict], ignore_failures: bool = True):
        """
        Create books from a list of books data, then add them to the BooksHandler

        Parameters
        ----------
        - books_data(list[dict]): a list of books data
        - ignore_failures(bool=True): whether to ignore or not the books that could not be added (log the error and show an error pop up)

        Returns
        - dict: books metadata based on the books real data
        """
        metadata: dict = self.metadata.get("books") or self._default_metadata["books"]
        # -- Migrate books data to the latest version--
        books_data = self.books_data_updater.run(
            books_data,
            metadata.get("version", 1),
            self._default_metadata["books"]["version"],
        )
        failures_count = 0
        for book_data in books_data:
            try:
                book_data["id"] = uuid.UUID(book_data["id"])

                # -- Convert "creation_date" into a datetime object
                if "creation_date" in book_data:
                    book_data["creation_date"] = datetime.strptime(
                        book_data["creation_date"],
                        contexts.ISO_8601_DATE_FMT["date_time"],
                    )

                book_data["reading_state"] = book_sys.Book.ReadingState[
                    book_data["reading_state"]
                ]

                # -- Convert reading start/end date into datetime objects --
                if "starting_read_date" in book_data:
                    book_data["starting_read_date"] = datetime.strptime(
                        book_data["starting_read_date"],
                        contexts.ISO_8601_DATE_FMT["date"],
                    )

                if "end_read_date" in book_data:
                    book_data["end_read_date"] = datetime.strptime(
                        book_data["end_read_date"],
                        contexts.ISO_8601_DATE_FMT["date"],
                    )
                # ----------------------------------------------------------

                # - The book read pages is the sum of all reading sessions read pages
                # The line below prevent the 'read_pages' attr of a book from having a value
                # Superior than the saved value, since each reading session of the book add it's 'read_pages'
                # The book read pages is the sum of all reading sessions read pages
                book_data["read_pages"] = 0
                # If the books has reading sessions
                if "reading_sessions" in book_data:
                    book_data["reading_sessions"] = self._deserialize_reading_sessions(
                        book_data["reading_sessions"]
                    )
                self.new_book(**book_data)

            except book_sys.BookExistsError:
                if not ignore_failures:
                    raise
                self.logger.error(
                    f"Failed to add book (ID={book_data.get('id')}) : another book with the same ID already exists"
                )
                failures_count += 1

            except Exception:
                if not ignore_failures:
                    raise
                failures_count += 1
                self.logger.exception(f"Failed to add book ID={book_data.get('id')} :")

        if failures_count:
            self.books_addition_error(failures_count)

        metadata_books_count = metadata.get("count")
        books_data_count = len(books_data)

        if metadata_books_count != books_data:
            self.logger.warning(
                f"Books metadata declare books count = {metadata_books_count}, but {books_data_count} have been added !"
            )
        self.fix_meta()

    def books_addition_error(self, failures_count: int):
        """
        Displays a error pop up (in english) that tell that a certain amount of books could not be loaded

        Parameters
        -----------
        - failures_count (int): the amount of books that could not be loaded
        """
        QtWidgets.QMessageBox.critical(
            None,
            "Books Loading Error",
            f"Failed to add a total amount of {failures_count} books !",
        )

    def load_and_add_books(
        self, custom_path: str | None = None, ignore_failures: bool = True
    ):
        """
        Load books data from a file and add them to the BooksHandler

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        - ignore_failures(bool=True): whether to ignore or not the books that could not be added (log the error and show an error pop up)
        """
        data = self.load_books(custom_path)
        self.add_books_from_data(data, ignore_failures)

    def load_shelves(self, custom_path: str | None = None):
        """
        Loads shelves data from a file and return them

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        """
        filepath = custom_path or self.res_files_api.get_res(
            "data.user.bookshelves.bookshelves"
        )

        caught_exception: bool = False
        error_message = ""

        data = []

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

        except FileNotFoundError:
            caught_exception = True
            error_message = "Failed to load shelves : Save file not found !"
            self.logger.error(error_message)

        except json.JSONDecodeError:
            caught_exception = True
            error_message = "Failed to load shelves : Save file is corrupted !"
            self.logger.error(error_message)

        except Exception:
            caught_exception = True
            error_message = "Failed to load shelves !"
            self.logger.exception("Failed to load shelves du to exception : ")

        # -- Show error pop-up if an error has been caught
        if caught_exception:
            QtWidgets.QMessageBox.warning(
                None,
                "Settings Error",
                error_message,
            )

        return data

    def load_and_add_shelves(self, custom_path: str | None = None):
        """
        Load shelves data from a file, and add them to the BooksHandler

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        """
        data = self.load_shelves(custom_path)
        self.add_shelves_from_data(data)

    def save_books(self, custom_path: str | None = None, ignore_failure: bool = True):
        """
        Saves books data in a file.

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        - ignore_failure (bool=True): whether to simply log exceptions or raise them
        """
        filepath = custom_path or self.res_files_api.get_res("data.user.books.books")
        data = self.get_books_data()
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f)

        except Exception:
            if not ignore_failure:
                raise
            self.logger.exception(
                f"Failed to save books data in {filepath} due to the following exception : "
            )

    def save_shelves(self, custom_path: str | None = None):
        """
        Saves shelves data in a file.

        Parameters
        ----------
        - custom_path (str): the path of the file. If not given/equal to `None`, then the value in the files indexes is used
        """
        filepath = custom_path or self.res_files_api.get_res(
            "data.user.bookshelves.bookshelves"
        )
        with open(filepath, "w") as f:
            json.dump(self.get_shelves_data(), f)

    def get_shelves_data(
        self, shelves: book_sys.ShelvesList | None = None
    ) -> list[dict]:
        """
        Returns a list of dictionnaries containing shelves data
        In contradiction to `Shelf.get_data()`, it return purely Python base objects
        """
        shelves_data = shelves or self.books_handler.shelves.values()
        data = []

        for shelf in shelves_data:
            shelf_data = shelf.get_infos()
            shelf_data["id"] = str(shelf_data["id"])
            shelf_data["creation_date"] = shelf_data["creation_date"].strftime(
                contexts.ISO_8601_DATE_FMT["date_time"]
            )  # Convert datetime object into a string
            shelf_data["books_ids"] = []
            shelf_data["parents_shelves_ids"] = [
                shelf.str_id() for shelf in shelf_data["parents_shelves"]
            ]
            if (
                self.books_handler.default_shelf.str_id()
                in shelf_data["parents_shelves_ids"]
            ):
                shelf_data["parents_shelves_ids"].remove(
                    self.books_handler.default_shelf.str_id()
                )
            del shelf_data["children_shelves"]
            del shelf_data["parents_shelves"]
            for book in shelf_data["books"]:
                shelf_data["books_ids"].append(book.str_id())

            del shelf_data["books"]
            shelf_data = self.books_handler._remove_empty_items(shelf_data)
            data.append(shelf_data)

        return data

    def add_shelves_from_data(self, shelves_data: list[dict]):
        """
        Create shelves and add them to BooksHandler using their data

        Parameters
        ----------
        - shelves_data(list[dict]): a list of shelves data
        """
        metadata = self.metadata.get("shelves") or self._default_metadata["shelves"]
        deferred_adoption_data: dict[str, list[str]] = {}
        for shelf_data in shelves_data:
            # -- Convert creation_date into a datetime object --
            if "creation_date" in shelf_data:
                shelf_data["creation_date"] = datetime.strptime(
                    shelf_data["creation_date"], contexts.ISO_8601_DATE_FMT["date_time"]
                )
            books = list(
                self.books_handler.convert_books_ids(
                    shelf_data.get("books_ids", [])
                ).values()
            )
            shelf_data["books"] = books
            shelf_data["id"] = uuid.UUID(shelf_data["id"])
            self.new_shelf(**shelf_data)
            deferred_adoption_data[str(shelf_data["id"])] = shelf_data.get(
                "parents_shelves_ids", []
            )
        self.books_handler.defered_shelf_adoption(deferred_adoption_data)
        meta_shelves_count = metadata.get("count")
        shelves_data_count = len(shelves_data)

        if meta_shelves_count != shelves_data_count:
            self.logger.warning(
                f"Shelves metadata declare shelves count={meta_shelves_count}, but {shelves_data_count} shelves have been loaded !"
            )
        self.fix_meta()

    def fix_meta(self):
        """
        Fix the library metadata using the real books handler data and the default metadata
        """
        books_meta = {
            "count": len(self.books_handler.books),
            "version": self._default_metadata["books"]["version"],
        }
        shelves_meta = {
            "count": len(self.books_handler.shelves),
            "version": self._default_metadata["shelves"]["version"],
        }

        self.metadata = {
            "books": books_meta,
            "shelves": shelves_meta,
            "version": self._default_metadata["metadata_version"],
        }
