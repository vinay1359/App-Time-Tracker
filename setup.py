"""
Setup script for Trackly
Private app time tracking for Windows and Linux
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
    version="1.2.0",
    author="Trackly Contributors",
    author_email="",
    description="Trackly - private app time tracking for Windows and Linux.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/vinay1359/App-Time-Tracker",
    packages=['backend', 'cli'],
    py_modules=['trackly', 'trackly_daemon'],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Utilities",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX :: Linux",
    ],
    python_requires=">=3.10",
    install_requires=[
        "psutil>=5.9.0",
        "rich>=13.0.0",
        "python-dateutil>=2.8.0",
        "pystray>=0.19.0",
        "Pillow>=12.2.0",
        "pywin32>=305; sys_platform == 'win32'",
    ],
    entry_points={
        "console_scripts": [
            "trackly=trackly:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
