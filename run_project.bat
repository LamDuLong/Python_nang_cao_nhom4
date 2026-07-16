@echo off
title Smart Credit DSS - Chuong trinh khoi chay tu dong
color 0A

:: Thiet lap che do UTF-8 cho Python de tranh loi ma hoa tieng Viet tren Windows Console
set PYTHONUTF8=1

echo =====================================================================
echo    HE THONG HO TRO QUYET DINH TIN DUNG THONG MINH - SMART CREDIT DSS
echo =====================================================================
echo.

:: 1. Kiem tra moi truong ao .venv
if not exist ".venv" (
    echo [LOI] Khong tim thay thu muc moi truong ao .venv!
    echo Vui long dam bao thu muc .venv ton tai trong thu muc du an.
    pause
    exit /b
)

echo [1/3] Dang kich hoat moi truong ao Python (.venv)...
call .venv\Scripts\activate.bat
echo [OK] Da kich hoat moi truong ao thanh cong.
echo.

:: 2. Kiem tra va huan luyen mo hinh ML (Predictive Model)
if exist "models\credit_model.pkl" goto model_exists

echo [2/3] Khong tim thay mo hinh ML (credit_model.pkl).
echo Dang tu dong chay huan luyen mo hinh hoc may tren tap du lieu gia lap...
echo.
.venv\Scripts\python.exe train_ml.py
if errorlevel 1 (
    echo [LOI] Da xay ra loi trong qua trinh huan luyen mo hinh!
    pause
    exit /b
)
echo.
echo [OK] Da huan luyen va luu mo hinh thanh cong tai models/credit_model.pkl.
goto start_server

:model_exists
echo [2/3] Da tim thay mo hinh ML da huan luyen tai: models\credit_model.pkl
echo.
echo Ban co muon huan luyen lai mo hinh hoc may khong?
set /p choice="Nhap Y de huan luyen lai, hoac nhan Enter de bo qua (Mac dinh: N): "
if /I "%choice%"=="Y" (
    echo.
    echo Dang huan luyen lai mo hinh hoc may...
    .venv\Scripts\python.exe train_ml.py
    echo [OK] Da hoan thanh huan luyen lai mo hinh.
) else (
    echo Bo qua buoc huan luyen lai mo hinh.
)

:start_server
echo.

:: 3. Khoi chay Flask Web Server
echo [3/3] Dang khoi chay Flask Web Server...
echo ---------------------------------------------------------------------
echo  UNG DUNG SE HOAT DONG TAI DIA CHI: http://127.0.0.1:5000
echo  Tai khoan Admin mac dinh:
echo    - Ten dang nhap: admin
echo    - Mat khau: admin123
echo ---------------------------------------------------------------------
echo  * Huong dan: Giu cua so nay hoat dong de duy tri Web Server.
echo  * Muon tat Server: Nhan phim to hop [Ctrl + C] hoac dong cua so nay.
echo  * Muon chay thu Client API: Hay mo mot cua so terminal moi va chay:
echo    .venv\Scripts\python.exe client_demo.py
echo ---------------------------------------------------------------------
echo.

.venv\Scripts\python.exe run.py

pause
