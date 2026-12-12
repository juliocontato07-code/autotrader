"""Script que o PyInstaller empacota. So chama o programa."""
import sys

if __name__ == "__main__":
    try:
        from autotrader.__main__ import main
    except ImportError:
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
        from autotrader.__main__ import main
    sys.exit(main())
