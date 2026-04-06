from setuptools import setup

setup(
    name="notebooklm-cli",
    version="0.1.0",
    py_modules=["cli"],
    install_requires=[
        "playwright>=1.40.0",
        "click>=8.1.0",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "notebooklm=cli:cli",
        ],
    },
)
