# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('scripts', 'scripts'), ('data', 'data'), ('core', 'core'), ('llm', 'llm'), ('ui', 'ui')]
binaries = []
hiddenimports = ['uuid', 'hashlib', 'json', 'logging', 'pathlib', 'sqlite3', 'data', 'data.config', 'data.database', 'core', 'core.file_scanner', 'core.categorization', 'core.file_operations', 'llm', 'llm.base', 'llm.prompts', 'llm.ollama_llm', 'ui', 'ui.main_window', 'ui.styles', 'ui.llm_dialog', 'ui.settings_dialog', 'ui.whitelist_dialog', 'ui.review_dialog', 'ui.preview_dialog', 'PyQt6', 'PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets']
tmp_ret = collect_all('PyQt6')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='AI_File_Sorter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
