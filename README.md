## Introduction

Reading is great, and so is playing. So why not combine the two? That's where Book Quest comes in.

_You read, you play._
Book Quest uses video game mechanics to give you the satisfaction of completing quests, defeating monsters, or simply leveling up… all while reading.

Please note that the project is still under development; therefore, many of the features many of the features described above have not been implemented yet.

## Installation

Unfortunately, Book Quest is currently only available for Windows or by building it from source.

### Windows

- Go to the [official releases page](https://github.com/SoloEnder/books-quest/releases), navigate to the latest release, and follow the instructions provided there.

### Building/Running from source code

- You must have Python 3.13.7 or later installed (an earlier version might work, but this has not been tested).
- Clone this repository (or download the source code):

```bash
git clone --depth=1 https://github.com/SoloEnder/books-quest.git

# Or, if you want to have access to the latest features before they comes out to the main branch :
git clone --depth=1 -b alpha  https://github.com/SoloEnder/books-quest.git
```

- Create and activate a Python virtual environment (optional, but recommended).
- Install the project dependencies:

```bash
pip install -r requirements.txt
```

#### Running from source :

```bash
python main.py
```

#### Building from source :

- Run the app builder :

```bash
python build_app #You can specify the destination folder here
```

## NOTE

BooksQuest is under development, so you may encounter bugs (report them [here](https://github.com/SoloEnder/books-quest/issues)).

## About

BooksQuest is developed by [SoloEnder](https://github.com/SoloEnder) under the MIT licenses.
It is packaged using PyInstaller, and the graphical user interface is built with the PySide6 library.
Current Version : 0.6.1
