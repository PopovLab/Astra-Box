"""Пакет Astra-Box: workspace, инфраструктура, движок исполнения и GUI.

Структура:
* ``navigator`` / ``workspace_layers`` / ``workspace_compat`` — слой workspace;
* ``Astra``/``Config``/``History``/``RaceZip``/``Task``/``models`` — доменные
  модели и форматы;
* ``common`` — общая инфраструктура (fsprobe/shell/wsl_discovery);
* ``engine`` — движок исполнения задач (Job, AstraJob, Kernel, раннеры);
* ``gui`` — GUI-слой (Tkinter).
"""
