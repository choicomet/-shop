@echo off
chcp 65001 >nul
rem #shop 지도 화면 실행: 이 파일을 더블클릭하면 서버를 켜고 브라우저로 화면을 연다.
rem 카카오 #shop 앱에 등록된 주소가 http://localhost:8770 이라서 포트는 8770 으로 고정.
cd /d "%~dp0"

if not exist kakao_key.js (
  echo [안내] kakao_key.js 가 없어요.
  echo   kakao_key.example.js 를 복사해서 kakao_key.js 로 저장하고,
  echo   따옴표 안에 shop-data\.env 의 KAKAO_JS_KEY 값을 넣어 주세요.
  echo   키가 없어도 지도만 빠지고 나머지 화면은 열려요.
  echo.
)

set PY=python
where python >nul 2>nul || set PY=..\..\shop-data\.venv\Scripts\python.exe

echo 서버를 켜요: http://localhost:8770/shop.html  (이 창을 닫으면 서버가 꺼져요)
start "" http://localhost:8770/shop.html
%PY% -m http.server 8770
pause
