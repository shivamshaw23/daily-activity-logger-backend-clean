@echo off
setlocal

cd /d C:\Users\shiva\OneDrive\Desktop\master

set "PYTHONHOME=C:\Program Files\MySQL\MySQL Shell 8.0\lib\Python3.12"
set "PYTHONPATH=C:\Users\shiva\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\LocalCache\local-packages\Python312\site-packages"

echo [%date% %time%] starting server >> server_launch.trace.log
"C:\Program Files\MySQL\MySQL Shell 8.0\lib\Python3.12\Lib\venv\scripts\nt\python.exe" manage.py runserver 127.0.0.1:8000 --noreload 1>>server_launch.out.log 2>>server_launch.err.log
echo [%date% %time%] server exited with code %errorlevel% >> server_launch.trace.log
