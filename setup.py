"""
Setup script for Trackly
Professional time tracking for developers
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = ""
if readme_file.exists():
    long_description = readme_file.read_text(encoding='utf-8')

setup(
    name="trackly",
    version="1.0.0",
    author="Trackly Contributors",
    author_email="",
    description="Trackly - Professional time tracking for developers. Private, local, and simple.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/vinay1359/App-Time-Tracker",
    packages=['backend', 'cli'],
    py_modules=['trackly'],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Utilities",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX :: Linux",
    ],
    python_requires=">=3.8",
    install_requires=[
        "psutil>=5.9.0",
        "rich>=13.0.0",
        "python-dateutil>=2.8.0",
        # Windows-specific
        "pygetwindow>=0.0.9; sys_platform == 'win32'",
        "pywin32>=305; sys_platform == 'win32'",
        "keyboard>=0.13.5; sys_platform == 'win32'",
    ],
    entry_points={
        "console_scripts": [
            "trackly=trackly:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
