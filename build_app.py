"""
This script build a release of the app using PyInstaller
You can pass the destination folder as argument

Usage :
    python build_app.py dest_path

If dest_path is not given, the default PyInstaller destination folder is used : "dist/"
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Literal

from app.utils import paths

SOURCE_PATH = Path(__file__).parent
BUILD_PATH = Path(sys.argv[1] if len(sys.argv) > 0 else "dist").joinpath("books-quest")


def check_and_make():
    """
    Check and make needed folders
    """
    if not BUILD_PATH.exists():
        BUILD_PATH.mkdir()


def build_executable(*args):
    subprocess.run(["pyinstaller", *args], check=True)


def change_paths_mode(new_mode: Literal["frozen", "unfrozen"]):
    """
    BooksQuest use different ways to determine the parent folder of the app,
    depending on whether it's being ran from source or from an executable
    To tell which way to use, the app rely on a variable 'MODE' in `app/utils/paths.py`.
    This variable can either have the value `frozen` (ran from executable) or `unfrozen` (ran from source)
    This function change the value of this variable to `new_mode` by rewriting the file itself.
    """
    with open(SOURCE_PATH.joinpath("app/utils/paths.py"), "r", encoding="utf-8") as f:
        content = f.readlines()

    for index, line in enumerate(content):
        if line.startswith("MODE"):
            new_line = f'MODE: typing.Literal["frozen", "unfrozen"] = "{new_mode}"\n'
            content[index] = new_line
            break

    with open(SOURCE_PATH.joinpath("app/utils/paths.py"), "w", encoding="utf-8") as f:
        f.write("".join(content))


def run():
    print(
        "Hello ! I'm the BooksQuest builder, i will now process to the building ! It may take a couple of minutes ^^"
    )

    # -- Set app mode to 'frozen', so the app can find the right base_path at launch
    print("Setting app mode to 'frozen'...")
    if paths.MODE == "unfrozen":
        change_paths_mode("frozen")

    print("Checking and making folders...")
    check_and_make()

    print("Cleaning dist folder...")
    clean_folder(BUILD_PATH)

    # Build executables
    print("Building app executable...")
    build_executable(
        "main.py",
        "--onedir",
        "--noconfirm",
        "-w",
        "--icon",
        r"app\assets\splashscreen\splashscreen.png",
        "-n",
        "books-quest",
        "--distpath",
        BUILD_PATH.parent,
        "--version-file",
        "version_infos.txt",
    )  # books quest
    print("Building updater executable...")
    build_executable(
        "updater/main.py",
        "--onefile",
        "--noconfirm",
        "-n",
        "updater.exe",
        "--version-file",
        "updater/version_infos.txt",
        "--icon",
        "updater/updater_x256.png",
        "-w",
        "--distpath",
        BUILD_PATH.resolve(),
    )

    # -- Create "app" folder --
    print("Creating 'app' folder...")
    BUILD_PATH.joinpath("app").mkdir()

    # -- Copy assets folder --
    print("Copying files...")
    shutil.copytree(
        SOURCE_PATH.joinpath("app/assets"), BUILD_PATH.joinpath("app/assets")
    )

    # -- Copy data folder --
    shutil.copytree(SOURCE_PATH.joinpath("app/data"), BUILD_PATH.joinpath("app/data"))

    # -- Clean data folder --
    print("Cleaning data folder...")
    remove_items(
        [
            BUILD_PATH.joinpath("app/data/user_data"),
            BUILD_PATH.joinpath("app/data/app_data/installation_infos.json"),
        ]
    )

    # -- Copy indexes.json --
    shutil.copy(
        SOURCE_PATH.joinpath("app/indexes.json"),
        BUILD_PATH.joinpath("app/indexes.json"),
    )

    # -- Copy app_infos.json
    shutil.copy(
        SOURCE_PATH.joinpath("app/app_infos.json"),
        BUILD_PATH.joinpath("app/app_infos.json"),
    )

    # -- Copy legal files/directories
    shutil.copy(
        SOURCE_PATH.joinpath("LICENSE"),
        BUILD_PATH.joinpath("LICENSE"),
    )
    shutil.copy(
        SOURCE_PATH.joinpath("THIRD_PARTY_NOTICE.txt"),
        BUILD_PATH.joinpath("THIRD_PARTY_NOTICE.txt"),
    )
    shutil.copytree(
        SOURCE_PATH.joinpath("licenses"),
        BUILD_PATH.joinpath("licenses"),
    )

    # -- Copy README.md
    shutil.copy(
        SOURCE_PATH.joinpath("README.md"),
        BUILD_PATH.joinpath("README.md"),
    )

    # -- Copy Updater files
    shutil.copy(
        SOURCE_PATH.joinpath("updater/update_instructions.json"),
        BUILD_PATH.joinpath("update_instructions.json"),
    )
    shutil.copy(
        SOURCE_PATH.joinpath("updater/update_manifest.json"),
        BUILD_PATH.joinpath("update_manifest.json"),
    )

    # -- Change app mode back to unfrozen --
    if paths.MODE == "unfrozen":
        change_paths_mode("unfrozen")
    print(f"All done !\nThe result is available at '{BUILD_PATH}'")


def clean_folder(folder: Path | str):
    """
    Remove the content of `folder`
    """
    if isinstance(folder, str):
        folder = Path(folder)
    content = [folder.joinpath(item) for item in os.listdir(folder)]
    remove_items(content)


def remove_items(items: list[Path]):
    """
    Remove a list of elements (in Pathlib objects), regardless if they are files or directory
    Doesn't raise an error if an element doesn't exists.
    """

    for item in items:
        if not item.exists():
            continue

        if item.is_file():
            os.remove(item)

        if item.is_dir():
            shutil.rmtree(item)


run()
