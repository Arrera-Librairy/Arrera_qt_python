"""Embarque les thèmes JSON dans les applications PyInstaller."""

from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("arrera_qt", includes=["theme/*.json"])
