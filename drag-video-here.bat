@echo off
rem Drag one or more videos onto this file to caption them.
if "%~1"=="" (
  echo Drag a video onto this file to add captions to it.
  goto end
)
:next
py -m reelcaps "%~1"
shift
if not "%~1"=="" goto next
:end
pause
