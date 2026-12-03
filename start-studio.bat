@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"
title sprite-gen 精灵生成工作台

set "VENV_DIR=%~dp0.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "FORCE_INSTALL=%SPRITE_GEN_REINSTALL%"
set "FORWARD_ARGS=1"
set "EXIT_CODE=0"

if /i "%~1"=="--reinstall" if "%~2"=="" (
    set "FORCE_INSTALL=1"
    set "FORWARD_ARGS=0"
)

if exist "%VENV_PY%" goto :check_venv

set "BASE_PY="
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 set "BASE_PY=python"
if defined BASE_PY goto :create_venv

py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 set "BASE_PY=py -3"
if defined BASE_PY goto :create_venv

set "EXIT_CODE=1"
echo 未找到 Python 3.11 或更高版本。请先安装 Python 3.11+ 并将其加入 PATH 后重试。
goto :fail

:create_venv
echo [1/3] 正在创建虚拟环境 .venv ...
%BASE_PY% -m venv "%VENV_DIR%"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo 创建虚拟环境失败，请确认 Python 已包含 venv 与 ensurepip 组件。
    goto :fail
)

:check_venv
"%VENV_PY%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if errorlevel 1 (
    set "EXIT_CODE=1"
    echo 当前 .venv 中的 Python 版本低于 3.11。请删除 .venv 文件夹后重新运行本脚本。
    goto :fail
)

set "NEED_INSTALL="
if defined FORCE_INSTALL set "NEED_INSTALL=1"
if not defined NEED_INSTALL (
    "%VENV_PY%" -I -c "import importlib.metadata, PIL, numpy, sprite_gen.serve.studio; importlib.metadata.version('sprite-gen')" >nul 2>&1
    if errorlevel 1 set "NEED_INSTALL=1"
)

if not defined NEED_INSTALL goto :launch

echo [2/3] 正在安装项目与依赖（首次启动可能需要几分钟）...
"%VENV_PY%" -m pip install -e .
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo 安装项目或依赖失败，请检查网络连接、PyPI 镜像或 pip 环境后重试。
    goto :fail
)

:launch
echo [3/3] 正在启动 sprite-gen 中文精灵生成工作台...
echo 提示：浏览器将自动打开工作台页面；按 Ctrl+C 或关闭此窗口可停止服务。
if "%FORWARD_ARGS%"=="0" goto :launch_plain
"%VENV_PY%" -m sprite_gen.cli compose --studio --lang zh-CN %*
goto :after_launch

:launch_plain
"%VENV_PY%" -m sprite_gen.cli compose --studio --lang zh-CN

:after_launch
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" goto :fail

endlocal & exit /b 0

:fail
if "%EXIT_CODE%"=="0" set "EXIT_CODE=1"
echo.
echo 启动失败（退出码 %EXIT_CODE%）。
if not defined SPRITE_GEN_NO_PAUSE pause
endlocal & exit /b %EXIT_CODE%
