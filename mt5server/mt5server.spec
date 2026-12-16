# PyInstaller spec for mt5server.exe
# Build: pyinstaller mt5server.spec

block_cipher = None

a = Analysis(
    ['mt5server.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'rpyc',
        'rpyc.core',
        'rpyc.core.protocol',
        'rpyc.core.service',
        'rpyc.utils.server',
        'rpyc.utils.classic',
        'rpyc.lib.compat',
        'MetaTrader5',
        'MetaTrader5._MetaTrader5',
        'MetaTrader5._mt5',
        'numpy',
        'pandas',
        'pytz',
        'numpy.core',
        'numpy.lib',
        'pandas.core',
        'pandas._libs',
        'pytz.tzfile',
        'pytz.lazy',
        'pytz.tzinfo',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'PIL',
        'IPython',
        'jupyter',
        'notebook',
        'pytest',
        'unittest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='mt5server',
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