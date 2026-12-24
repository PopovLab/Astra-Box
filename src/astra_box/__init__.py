"""Пакет Astra-Box: workspace, инфраструктура, движок исполнения и GUI.

Структура:
* ``workspace`` (``navigator`` / ``layers`` / ``compat``) — слой workspace;
* ``astra``/``Config``/``History``/``RaceZip``/``Task``/``models`` — доменные
  модели и форматы (``astra`` — знание о программе ASTRA);
* ``common`` — общая инфраструктура (fsprobe/shell/wsl_discovery);
* ``engine`` — движок исполнения задач (Job, AstraJob, Kernel, раннеры);
* ``gui`` — GUI-слой (Tkinter).
"""
