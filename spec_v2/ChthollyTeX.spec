# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['D:\\minitexlive\\_chtholly_work\\app\\main.py'],
    pathex=['D:\\minitexlive\\_chtholly_work\\app', 'D:\\minitexlive\\_chtholly_work\\pydeps'],
    binaries=[],
    datas=[('D:\\minitexlive\\_chtholly_work\\app\\assets', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['numpy', 'scipy', 'pandas', 'PIL', 'lxml', 'botocore', 'aiohttp', 'psutil', 'yaml', 'tqdm', 'charset_normalizer', 'dateutil', 'tzdata', 'multidict', 'yarl', 'frozenlist', 'propcache', 'attrs', 's3transfer', 'jmespath'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ChthollyTeX',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='D:\\minitexlive\\_chtholly_work\\version_info.txt',
    icon=['D:\\minitexlive\\_chtholly_work\\app\\assets\\logo.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ChthollyTeX',
)
