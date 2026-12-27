"""
A utility module with various compatibility classes and methods

Classes
-------
- BooksDataCompat : A compatibility tool to convert books data from one version to another
"""

from datetime import datetime

from app.utils import contexts


class BooksDataCompat:
    """
    This class goal is to allow migrating data from a lower version to a greater version, e.g. v1 to v3

    Attributes
    ----------
    - compat_methods(dict): a dictionnary that store every compatibility methods that this class has (the keys are the target version, the values are the methods)
    """

    def __init__(self):
        self.compat_methods = {"1": self.v1_v2_compat, "3": self.v3_v4_compat}

    def run(
        self,
        books_data: list[dict],
        base_version: int,
        max_version: int,
    ):
        """
        Apply compatibility patch to books data

        Parameters
        ----------
        - books_data(list[dict]): the data to patch
        - base_version(int): the version of the books data
        - max_version(int): the version in which the books data will be updated

        Rreturns
        --------
        - list[dict]: the updated books data
        """
        data = list(books_data)
        for v in range(base_version, max_version):
            print(f"{max_version=}, {base_version=}, {v=}")
            if str(v) in self.compat_methods:
                data = self.compat_methods[str(v)](data)

        return data

    @staticmethod
    def v1_v2_compat(
        books_data: list[dict],
    ) -> list[dict]:
        """
        Convert v1 books data to v2 books data and return the result
        """
        old_new_readings_state = {
            "unread": "UNREAD",
            "on_reading": "CURRENTLY_READING",
            "finished": "FINISHED",
        }
        new_data = []
        for data in books_data:
            patched_data = {**data}
            if "status" in data:
                patched_data["reading_state"] = old_new_readings_state[data["status"]]
            new_data.append(patched_data)

        return new_data

    @staticmethod
    def v3_v4_compat(books_data: list[dict]) -> list[dict]:
        """
        Update a list of books data from v3 to v4
        """

        def patch_readings_session(readings_sessions_data: dict):
            """
            Update a list of readings sessions data from v3 to v4
            """
            patched_data = []
            for rs in readings_sessions_data:
                patched_rs = {**rs}
                patched_rs["start_date"] = datetime(
                    *patched_rs["start_date"].values()
                ).strftime(contexts.ISO_8601_DATE_FMT["date"])
                patched_rs["end_date"] = datetime(
                    *patched_rs["end_date"].values()
                ).strftime(contexts.ISO_8601_DATE_FMT["date"])
                patched_data.append(patched_rs)
            return patched_data

        new_data = []
        for data in books_data:
            patched_data = {**data}
            if "reading_sessions" in data:
                patched_data["reading_sessions"] = patch_readings_session(
                    patched_data["reading_sessions"]
                )
            new_data.append(patched_data)

        return new_data
