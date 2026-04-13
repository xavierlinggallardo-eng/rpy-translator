#!/usr/bin/env python3
"""Main entry point for RPY Translator."""


import sys
import os

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    import tkinter as tk
except ImportError:
    print("Error: tkinter is not available. GUI requires tkinter.")
    print("On Linux, install with: sudo apt-get install python3-tk")
    sys.exit(1)


def main():
    """Main entry point."""
    from src.gui import run_gui
    
    # Handle tkinter path on some systems
    try:
        import tkinter
    except ImportError:
        # Try to find tkinter in common locations
        possible_paths = [
            '/usr/lib/python3.10/lib-dynload',
            '/usr/lib/python3.11/lib-dynload',
            '/usr/lib/python3.12/lib-dynload',
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                tkinter_path = os.path.join(path, '_tkinter.so')
                if os.path.exists(tkinter_path):
                    sys.path.insert(0, path)
                    try:
                        import tkinter
                        break
                    except ImportError:
                        pass
        
        # If still not available, show error
        try:
            import tkinter
        except ImportError:
            print("Error: Could not initialize tkinter.")
            print("Please ensure tkinter is installed:")
            print("  - Ubuntu/Debian: sudo apt-get install python3-tk")
            print("  - Fedora/RHEL: sudo dnf install python3-tkinter")
            print("  - Windows/Mac: Use system Python with tkinter support")
            sys.exit(1)
    
    run_gui()


if __name__ == "__main__":
    main()
