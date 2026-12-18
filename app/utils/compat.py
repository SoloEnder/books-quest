"""
A utility module with various compatibility classes and methods

Classes
-------
- BooksDataCompat : A compatibility tool to convert books data from one version to another
"""


class BooksDataCompat:
    """
    This class goal is to allow migrating data from a lower version to a greater version, e.g. v1 to v3

    Attributes
    ----------
    - compat_methods(dict): a dictionnary that store every compatibility methods that this class has (the keys are the target version, the values are the methods)
    """

    def __init__(self):
        self.compat_methods = {"1": self.v1_v2_compat}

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
        for v in range((max_version + 1) - base_version):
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
