"""
Various enums and variables that are used for contexts by others modules
"""

import enum

# -- The format for date and time, folling ISO 8601 (prolly) --
ISO_8601_DATE_FMT = {
    "date_time": "%Y-%m-%d %H:%M:%S",
    "date": "%Y-%m-%d",
    "time": "%H:%M:%S",
}


class SortsOptions(enum.Enum):
    """
    Sorts options
    """

    MOST_RECENT = "MOST_RECENT"
    LEAST_RECENT = "LEAST_RECENT"
    NAME_AZ = "NAME_AZ"
    NAME_ZA = "NAME_ZA"


class EditorMode(enum.Enum):
    """
    Describe the state of an editor
    """

    CREATION = enum.auto()
    EDITION = enum.auto()
