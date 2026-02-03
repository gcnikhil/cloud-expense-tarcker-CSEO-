@echo off
echo ============================================================
echo    CSEO - Starting BOTH Backends
echo ============================================================
echo.
echo Starting Admin Backend (Port 5000)...
start "CSEO Admin" cmd /k python admin_app.py

echo Starting User Backend (Port 5001)...
start "CSEO User" cmd /k python user_app.py

echo.
echo ============================================================
echo    Both backends are starting in separate windows!
echo ============================================================
echo    Admin Dashboard: http://localhost:5000
echo    User Portal:     http://localhost:5001
echo ============================================================
echo.
pause
