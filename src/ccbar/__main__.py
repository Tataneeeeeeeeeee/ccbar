"""python3 -m ccbar (with src/ on the path), or python3 src/ccbar: run ccbar from the package, in development.
Not part of ccbar.py, which runs main() itself."""
if __package__:
    from .cli import main
else:  # python3 src/ccbar: the folder runs as a script, outside its package; import the package from src/
    import os
    import sys
    sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    from ccbar.cli import main

main()
