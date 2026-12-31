# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = ['sherif_chemistry_toolkit', 'sherif_chemistry_toolkit.chemistry_core', 'sherif_chemistry_toolkit.designers', 'sherif_chemistry_toolkit.main_window', 'sherif_chemistry_toolkit.periodic_enhancements', 'sherif_chemistry_toolkit.periodic_table_data', 'sherif_chemistry_toolkit.theme', 'sherif_chemistry_toolkit.widgets', 'tkinter.filedialog', 'tkinter.messagebox', 'tkinter.scrolledtext', 'tkinter.ttk']
hiddenimports += collect_submodules('sympy', filter=lambda name: '.tests' not in name and '.benchmarks' not in name and name != 'sympy.testing')


a = Analysis(
    ['sherif_chemistry_toolkit_ultimate_plus_visual_studio.py'],
    pathex=[],
    binaries=[],
    datas=[('sherif_chemistry_toolkit\\assets', 'sherif_chemistry_toolkit\\assets'), ('sherif_chemistry_toolkit\\*.pyc', 'sherif_chemistry_toolkit')],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['sherif_chemistry_toolkit.chemistry_ai_workspace', 'sherif_chemistry_toolkit.chemistry_router', 'sherif_chemistry_toolkit.query_classifier', 'sherif_chemistry_toolkit.explanation_engine', 'sherif_chemistry_toolkit.input_parser', 'sherif_chemistry_toolkit.output_formatter'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SherifChemistryToolkitUltimatePlus',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['sherif_chemistry_toolkit\\assets\\sherif_chemistry_studio_professional.ico'],
)
