import os
import sys

# Make the package importable (docs/ -> ../src)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

project = "AeroCO2"
extensions = [
    "sphinx.ext.autodoc",    # reads the docstrings from the code
    "sphinx.ext.napoleon",   # understands Google style (Args / Returns / Raises)
]
napoleon_use_ivar = True     # avoids duplicate warnings for "Attributes:"
